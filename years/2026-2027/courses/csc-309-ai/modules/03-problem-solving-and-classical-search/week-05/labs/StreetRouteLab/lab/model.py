"""Road records have physical distance, average speed and explicit direction."""
from dataclasses import dataclass,asdict
import json,math,random,copy
from pathlib import Path
from .search import Search,path

@dataclass(frozen=True)
class Road:
    id:str
    name:str
    source:str
    target:str
    one_way:bool
    distance_km:float
    average_speed_kmh:float
    points:list
    @property
    def minutes(self):return 60*self.distance_km/self.average_speed_kmh

class City:
    def __init__(self,data):
        self.data=data;self.positions=data['junctions'];self.start=data['start'];self.goal=data['goal']
        self.roads=[Road(**r) for r in data['roads']];self.arcs={};self.adj={v:[] for v in self.positions}
        ids=set()
        for r in self.roads:
            if r.id in ids:raise ValueError('Duplicate road id')
            ids.add(r.id)
            if r.distance_km<=0 or r.average_speed_kmh<=0:raise ValueError('Road distances and speeds must be positive.')
            if r.source not in self.positions or r.target not in self.positions:raise ValueError('Unknown road endpoint')
            if r.points[0]!=self.positions[r.source] or r.points[-1]!=self.positions[r.target]:raise ValueError('Road geometry must meet its junctions.')
            minimum=sum(math.dist(a,b) for a,b in zip(r.points,r.points[1:]))*data['km_per_unit']
            if r.distance_km+1e-9<minimum:raise ValueError('Road distance is shorter than its geometry; heuristic would be unsafe.')
            self._arc(r,False)
            if not r.one_way:self._arc(r,True)
        self.max_speed=max(r.average_speed_kmh for r in self.roads)
        for values in self.adj.values():values.sort(key=lambda v:(v[1],v[0]))

    def _arc(self,r,reverse):
        key=r.id+(':reverse' if reverse else ':forward')
        a,b=(r.target,r.source) if reverse else (r.source,r.target)
        arc=dict(id=key,road_id=r.id,name=r.name,source=a,target=b,distance_km=r.distance_km,
                 average_speed_kmh=r.average_speed_kmh,minutes=r.minutes,points=list(reversed(r.points)) if reverse else r.points)
        self.arcs[key]=arc;self.adj[a].append((key,b,r.minutes))

    def successors(self,state):return self.adj[state]
    def heuristic(self,state):
        return 60*math.dist(self.positions[state],self.positions[self.goal])*self.data['km_per_unit']/self.max_speed
    def snapshot(self):
        return dict(**self.data,road_times={r.id:r.minutes for r in self.roads},
                    heuristics={v:self.heuristic(v) for v in self.positions},max_speed=self.max_speed)

DATA=Path(__file__).resolve().parent.parent/'data'
CITIES=[City(json.loads(p.read_text())) for p in sorted(DATA.glob('map_*.json'),key=lambda p:int(p.stem.split('_')[-1]))]

class Model:
    def __init__(self,preset=0):
        self.index=preset;self.city=City(copy.deepcopy(CITIES[preset].data));self.search=None;self.traffic=dict(kind='authored',seed=None,minimum=15,maximum=80)
        self.message='Choose a method, then Plan & drive. Click a road to inspect its distance, speed and travel time.'
    def command(self,route,data):
        if route=='configure':
            index=int(data.get('preset',0))
            if not 0<=index<len(CITIES):raise ValueError('Invalid map')
            self.index=index;self.city=City(copy.deepcopy(CITIES[index].data));self.search=None;self.traffic=dict(kind='authored',seed=None,minimum=15,maximum=80);self.message='Map loaded with authored speeds. Car is at S.'
        elif route=='traffic':
            kind=data.get('kind','random')
            updated=copy.deepcopy(self.city.data)
            if kind=='authored':
                updated=copy.deepcopy(CITIES[self.index].data)
                traffic=dict(kind='authored',seed=None,minimum=15,maximum=80)
            elif kind=='random':
                seed=int(data.get('seed',42));low=int(data.get('minimum',15));high=int(data.get('maximum',80))
                if not 5<=low<=high<=130:raise ValueError('Speed range must satisfy 5 ≤ minimum ≤ maximum ≤ 130 km/h.')
                rng=random.Random(seed)
                for road in updated['roads']:road['average_speed_kmh']=rng.randint(low,high)
                traffic=dict(kind='random',seed=seed,minimum=low,maximum=high)
            elif kind=='manual':
                road_id=data.get('road_id');speed=float(data.get('speed',0))
                if not math.isfinite(speed) or not 5<=speed<=130:raise ValueError('Speed must be 5–130 km/h.')
                target=next((r for r in updated['roads'] if r['id']==road_id),None)
                if target is None:raise ValueError('Select a road first.')
                target['average_speed_kmh']=speed
                traffic=dict(self.traffic,kind='edited')
            else:raise ValueError('Unknown traffic scenario')
            city=City(updated)  # Rebuild arc costs and the maximum-speed heuristic.
            self.city=city;self.traffic=traffic;self.search=None
            self.message='Road speeds updated. Old plan cleared; car reset to S. Plan again to compare.'
        elif route=='reset':self.search=None;self.message='Reset. Car is at S.'
        elif route=='search':
            kind=data.get('heuristic','time')
            if kind not in ('time','zero'):raise ValueError('Unknown heuristic')
            self.search=Search(self.city.start,lambda s:s==self.city.goal,self.city.successors,
                               self.city.heuristic if kind=='time' else lambda s:0,
                               data.get('method','astar'),data.get('max_expanded',100000),data.get('max_seconds',15))
            self.message='Planning. The car stays at S while candidate routes are examined.'
        elif route=='advance':
            if self.search:self.search.advance(data.get('batch',1));self.message='Search: '+self.search.status.replace('_',' ')+'.'
        elif route=='stop':
            if self.search:self.search.status='stopped'
            self.message='Stopped.'
        else:raise ValueError('Unknown operation')
        return self.snapshot()
    def snapshot(self):
        s=self.search.snapshot() if self.search else None
        preview=[]
        if self.search:preview=path(self.search.current)[1]
        return dict(map=self.city.snapshot(),presets=[c.data['name'] for c in CITIES],preset=self.index,
                    message=self.message,traffic=self.traffic,search=s,route=[self.city.arcs[a] for a in self.search.solution] if self.search and self.search.status=='found' else [],
                    preview_route=[self.city.arcs[a] for a in preview],visited=sorted(self.search.closed) if self.search else [])
