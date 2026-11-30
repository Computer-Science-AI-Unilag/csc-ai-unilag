"""Ten small directed road networks. Add maps here without changing the engine."""
from dataclasses import dataclass

@dataclass(frozen=True)
class RoadMap:
    name: str
    description: str
    positions: dict
    edges: tuple
    heuristics: dict
    start: str = 'S'
    goal: str = 'G'

    def successors(self, city):
        # Alphabetical order is intentional: reproducible ties in class.
        return sorted((v, cost) for u, v, cost in self.edges if u == city)

    def as_dict(self):
        return dict(name=self.name, description=self.description,
                    positions=self.positions, edges=self.edges,
                    heuristics=self.heuristics, start=self.start, goal=self.goal)

MAPS = [
 RoadMap('01 · Two routes', 'Two equal-length routes. BFS and DFS explore in different orders.',
  {'S':(.12,.50),'A':(.40,.22),'B':(.40,.78),'G':(.85,.50)},
  (('S','A',1),('S','B',1),('A','G',1),('B','G',1)),
  {'S':2,'A':1,'B':1,'G':0}),
 RoadMap('02 · Shared destination', 'The diamond: two paths reach C. Compare duplicate C nodes in tree and graph search.',
  {'S':(.10,.50),'A':(.36,.18),'B':(.36,.82),'C':(.65,.50),'G':(.90,.50)},
  (('S','A',1),('S','B',1),('A','C',1),('B','C',1),('C','G',1)),
  {'S':2,'A':2,'B':2,'C':1,'G':0}),
 RoadMap('03 · Deep detour', 'DFS follows A into a long branch; BFS finds the shallower route through B.',
  {'S':(.10,.45),'A':(.30,.20),'B':(.38,.80),'C':(.50,.15),'D':(.70,.20),'E':(.82,.44),'G':(.80,.80)},
  (('S','A',1),('S','B',1),('A','C',1),('C','D',1),('D','E',1),('E','G',1),('B','G',1)),
  {'S':2,'A':3,'B':1,'C':2,'D':1,'E':1,'G':0}),
 RoadMap('04 · Cheap long route', 'The two-edge route costs 10; the three-edge route costs 3. BFS minimises moves, UCS minimises cost.',
  {'S':(.10,.50),'A':(.48,.18),'B':(.32,.80),'C':(.64,.80),'G':(.90,.50)},
  (('S','A',5),('A','G',5),('S','B',1),('B','C',1),('C','G',1)),
  {'S':2,'A':3,'B':2,'C':1,'G':0}),
 RoadMap('05 · The roundabout', 'The A–B–C cycle makes infinitely many tree paths. Graph search rejects repeated states.',
  {'S':(.10,.50),'A':(.35,.20),'B':(.65,.20),'C':(.50,.70),'D':(.78,.80),'G':(.92,.45)},
  (('S','A',1),('A','B',1),('B','C',1),('C','A',1),('A','D',3),('D','G',1)),
  {'S':3,'A':3,'B':3,'C':3,'D':1,'G':0}),
 RoadMap('06 · Greedy trap', 'The lecture example: greedy returns cost 9; UCS and A* return cost 4.',
  {'S':(.10,.50),'A':(.48,.18),'B':(.48,.50),'C':(.48,.82),'G':(.90,.50)},
  (('S','A',2),('S','B',1),('S','C',1),('A','G',2),('B','G',8),('C','G',20)),
  {'S':0,'A':2,'B':1,'C':10,'G':0}),
 RoadMap('07 · Better path discovered', 'C is first discovered with cost 7, then improved to cost 3. Watch the old frontier entry become superseded.',
  {'S':(.10,.50),'A':(.36,.20),'B':(.36,.80),'C':(.67,.50),'G':(.90,.50)},
  (('S','A',2),('S','B',1),('A','C',1),('B','C',6),('C','G',2)),
  {'S':3,'A':2,'B':2,'C':1,'G':0}),
 RoadMap('08 · Reopening matters', 'Admissible but inconsistent h: A* must reopen A to find cost 5. Permanent closing returns cost 6.',
  {'S':(.12,.50),'A':(.52,.22),'B':(.52,.80),'G':(.90,.22)},
  (('S','A',3),('S','B',1),('B','A',1),('A','G',3)),
  {'S':0,'A':0,'B':4,'G':0}),
 RoadMap('09 · Two-way streets', 'Every displayed connection has roads in both directions. Tree search also creates immediate return journeys.',
  {'S':(.10,.50),'A':(.32,.20),'B':(.32,.80),'C':(.62,.20),'D':(.62,.80),'G':(.90,.50)},
  tuple((u,v,c) for a,b,c in [('S','A',2),('S','B',2),('A','C',2),('B','D',1),('A','B',2),('C','D',2),('C','G',2),('D','G',3)] for u,v in [(a,b),(b,a)]),
  {'S':4,'A':3,'B':3,'C':2,'D':2,'G':0}),
 RoadMap('10 · Crossroads', 'A larger network with converging routes and cycles. Use zoom and pan as the tree grows.',
  {'S':(.08,.50),'A':(.28,.15),'B':(.28,.50),'C':(.28,.85),'D':(.52,.25),'E':(.52,.75),'F':(.74,.25),'H':(.74,.75),'G':(.93,.50)},
  (('S','A',2),('S','B',1),('S','C',3),('A','D',3),('B','D',2),('B','E',4),('C','E',1),('D','F',2),('D','B',2),('E','H',2),('E','D',2),('F','G',3),('H','G',2),('H','C',2)),
  {'S':5,'A':5,'B':4,'C':4,'D':3,'E':3,'F':2,'H':2,'G':0}),
]

def validate_maps():
    for road in MAPS:
        assert road.start in road.positions and road.goal in road.positions
        assert set(road.heuristics) == set(road.positions)
        assert len({(u,v) for u,v,c in road.edges}) == len(road.edges)
        assert all(u in road.positions and v in road.positions and c > 0 for u,v,c in road.edges)

validate_maps()
