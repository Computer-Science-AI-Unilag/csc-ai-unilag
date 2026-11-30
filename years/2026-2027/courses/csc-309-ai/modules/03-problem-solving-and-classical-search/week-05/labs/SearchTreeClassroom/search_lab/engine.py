"""Incremental search; independent of the UI and HTTP server.

A Node represents one path, not one city. One step selects a live frontier
node and either expands it, recognises a goal, or handles a depth cutoff.
"""
from dataclasses import dataclass, field, asdict
from .maps import MAPS

METHODS = ('bfs', 'dfs', 'ids', 'ucs', 'greedy', 'astar')

@dataclass
class Node:
    id: int
    city: str
    parent: int | None
    g: float
    h: float
    depth: int
    edge_cost: float = 0
    status: str = 'frontier'
    reason: str = ''
    children: list = field(default_factory=list)

class SearchSession:
    def __init__(self, map_index=0, method='bfs', mode='tree',
                 reopen=True, heuristic='map', node_limit=1500):
        if not isinstance(map_index, int) or not 0 <= map_index < len(MAPS):
            raise ValueError('Map index must be between 0 and 9.')
        if method not in METHODS or mode not in ('tree','graph'):
            raise ValueError('Unknown search method or mode.')
        if heuristic not in ('map','zero'):
            raise ValueError('Unknown heuristic.')
        if not isinstance(node_limit,int) or not 50 <= node_limit <= 10000:
            raise ValueError('Node limit must be between 50 and 10000.')
        self.road = MAPS[map_index]
        self.config = dict(map_index=map_index,method=method,mode=mode,
                           reopen=bool(reopen),heuristic=heuristic,node_limit=node_limit)
        self.method, self.mode = method,mode
        self.nodes=[];self.frontier=[];self.best={};self.closed=set()
        self.events=[];self.step_count=0;self.expanded=0;self.generated=0
        self.rejected=0;self.reopened=0;self.frontier_peak=1
        self.limit=0;self.iteration=1;self.cutoff_seen=False
        self.status='ready';self.current=None;self.solution=[]
        self._start_iteration()
        self.message='Start node S is on the frontier. Next selects the next node.'

    def _new(self,city,parent=None,cost=0):
        ancestor=self.nodes[parent] if parent is not None else None
        node=Node(len(self.nodes),city,parent,
                  (ancestor.g if ancestor else 0)+cost,
                  self.road.heuristics[city] if self.config['heuristic']=='map' else 0,
                  ancestor.depth+1 if ancestor else 0,cost)
        self.nodes.append(node)
        if ancestor:ancestor.children.append(node.id)
        return node

    def _start_iteration(self):
        # Iterative deepening displays just the current pass, resets records.
        self.nodes=[];self.frontier=[];self.best={};self.closed=set()
        self.current=None;self.cutoff_seen=False
        root=self._new(self.road.start)
        self.frontier.append(root.id);self.best[root.city]=root.id

    def priority(self,node):
        if self.method=='ucs':return node.g
        if self.method=='greedy':return node.h
        if self.method=='astar':return node.g+node.h
        return node.depth

    def ordered_frontier(self):
        live=[i for i in self.frontier if self.nodes[i].status=='frontier']
        if self.method in ('dfs','ids'):return list(reversed(live))
        if self.method=='bfs':return live
        return sorted(live,key=lambda i:(self.priority(self.nodes[i]),i))

    def path(self,node_id):
        result=[]
        while node_id is not None:
            result.append(node_id);node_id=self.nodes[node_id].parent
        return list(reversed(result))

    def _record(self,message):
        self.message=message
        self.events.append(f'{self.step_count:03d}  {message}')
        self.events=self.events[-150:]

    def step(self):
        if self.status in ('goal','failure','limit'):return self.snapshot()
        order=self.ordered_frontier()
        if not order:
            if self.method=='ids' and self.cutoff_seen:
                self.step_count+=1;self.limit+=1;self.iteration+=1
                self._start_iteration();self.status='running'
                self._record(f'New iterative-deepening pass: depth limit {self.limit}. Tree and duplicate records reset; totals retained.')
            else:
                self.status='failure';self._record('Frontier empty. No solution exists in the searched space.')
            return self.snapshot()
        node=self.nodes[order[0]]
        successors=self.road.successors(node.city)
        expands=node.city!=self.road.goal and not (self.method=='ids' and node.depth>=self.limit)
        if expands and len(self.nodes)+len(successors)>self.config['node_limit']:
            self.status='limit';self._record('Display node limit reached before expansion. This is a safety stop, not proof of failure. Reset or raise the limit.')
            return self.snapshot()
        self.frontier=order[1:] if self.method not in ('dfs','ids') else list(reversed(order[1:]))
        self.step_count+=1;self.current=node.id;self.status='running'
        if node.city==self.road.goal:
            node.status='goal';self.status='goal';self.solution=self.path(node.id)
            self._record(f'Goal selected: cost {node.g:g}, {node.depth} moves. Goal is tested on removal; it is not expanded.')
            return self.snapshot()
        if self.method=='ids' and node.depth>=self.limit:
            node.status='cutoff';node.reason=f'Depth limit {self.limit}'
            self.cutoff_seen=True
            self._record(f'#{node.id} {node.city}: depth cutoff at {self.limit}; no children generated.')
            return self.snapshot()
        node.status='expanded';self.expanded+=1;self.closed.add(node.city)
        accepted=[];details=[]
        for city,cost in successors:
            child=self._new(city,node.id,cost);self.generated+=1
            keep,reason=self._accept(child)
            child.reason=reason
            if keep:accepted.append(child.id)
            else:child.status='pruned';self.rejected+=1
            details.append(f'{city} #{child.id}: {reason}')
        # Reverse stack insertion so alphabetical A is expanded before B.
        self.frontier.extend(reversed(accepted) if self.method in ('dfs','ids') else accepted)
        self.frontier_peak=max(self.frontier_peak,len(self.ordered_frontier()))
        self._record(f'Expanded #{node.id} {node.city} (g={node.g:g}, depth={node.depth}). '+('; '.join(details) or 'No outgoing roads.'))
        if not self.ordered_frontier() and not (self.method=='ids' and self.cutoff_seen):
            self.status='failure';self.message+=' Frontier empty: no solution.'
        return self.snapshot()

    def _accept(self,child):
        if self.mode=='tree':return True,'accepted: a separate path'
        old_id=self.best.get(child.city)
        if old_id is None:
            self.best[child.city]=child.id;return True,'new state'
        old=self.nodes[old_id]
        if self.method in ('bfs','dfs','greedy'):
            return False,f'duplicate of #{old.id}: already discovered'
        # IDS uses remaining-depth dominance, not cost dominance.
        better=child.depth<old.depth if self.method=='ids' else child.g<old.g
        if not better:
            return False,f'not better than #{old.id} ({"depth" if self.method=="ids" else "g"}={old.depth if self.method=="ids" else old.g:g})'
        closed=child.city in self.closed
        if closed and not self.config['reopen'] and self.method in ('ucs','astar'):
            return False,f'closed #{old.id}; reopening disabled'
        if old.status=='frontier':
            old.status='superseded';old.reason=f'Better path at #{child.id}'
        self.best[child.city]=child.id
        if closed:
            self.closed.remove(child.city);self.reopened+=1
            return True,f'reopened: improves #{old.id}'
        return True,f'improves #{old.id}'

    def snapshot(self):
        return dict(config=self.config,map=self.road.as_dict(),nodes=[asdict(n) for n in self.nodes],
                    frontier=self.ordered_frontier(),closed=sorted(self.closed),
                    current=self.current,solution=self.solution,status=self.status,
                    message=self.message,events=self.events,
                    stats=dict(steps=self.step_count,expanded=self.expanded,generated=self.generated,
                               pruned=self.rejected,reopened=self.reopened,frontier_peak=self.frontier_peak,
                               visible_nodes=len(self.nodes),iteration=self.iteration,depth_limit=self.limit))
