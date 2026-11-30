"""Incremental graph search shared in design, copied into each standalone app.
Yield one event per selected node. No UI, drawing, or wall-clock delays here.
"""
from collections import deque
from dataclasses import dataclass
import heapq
import time

METHODS=('bfs','dfs','ids','ucs','greedy','astar')
@dataclass
class Node:
    state: object
    parent: object=None
    action: object=None
    cost: float=0
    depth: int=0

def path(node):
    states=[];actions=[]
    while node:
        states.append(node.state)
        if node.parent is not None:actions.append(node.action)
        node=node.parent
    return list(reversed(states)),list(reversed(actions))

class Search:
    def __init__(self,start,goal,successors,heuristic,method='astar',max_expanded=100000,max_seconds=15):
        if method not in METHODS:raise ValueError('Unknown search method')
        self.start,self.goal,self.successors,self.h=start,goal,successors,heuristic
        self.method=method;self.max_expanded=int(max_expanded);self.max_seconds=float(max_seconds)
        if not 1<=self.max_expanded<=1000000 or not .1<=self.max_seconds<=120:raise ValueError('Invalid search budget')
        self.expanded=0;self.generated=0;self.reopened=0;self.peak=1;self.compute_seconds=0
        self.status='searching';self.current=Node(start);self.solution=[];self.states=[]
        self.limit=0;self.iteration=1;self.serial=0;self.cutoff=False;self._reset_pass()

    def _reset_pass(self):
        root=Node(self.start);self.queue=deque();self.heap=[];self.best={self.start:0};self.closed=set();self.cutoff=False
        self.current=root;self._push(root)

    def _value(self,n):
        return n.depth if self.method=='ids' else n.cost

    def _push(self,n):
        if self.method in ('bfs','dfs','ids'):self.queue.append(n)
        else:
            score=n.cost if self.method=='ucs' else self.h(n.state) if self.method=='greedy' else n.cost+self.h(n.state)
            heapq.heappush(self.heap,(score,self.serial,n));self.serial+=1

    def frontier_count(self):return len(self.queue)+len(self.heap)

    def _pop(self):
        if self.method in ('dfs','ids'):return self.queue.pop()
        if self.method=='bfs':return self.queue.popleft()
        return heapq.heappop(self.heap)[2]

    def advance(self,batch=1):
        if self.status!='searching':return self.snapshot()
        start_time=time.perf_counter()
        try:
            for _ in range(max(1,min(int(batch),500))):
                if self.compute_seconds+time.perf_counter()-start_time>=self.max_seconds:
                    self.status='time_limit';break
                if not self.frontier_count():
                    if self.method=='ids' and self.cutoff:
                        self.limit+=1;self.iteration+=1;self._reset_pass()
                    else:self.status='failure';break
                node=self._pop()
                if self.method in ('ucs','astar','ids') and self._value(node)>self.best.get(node.state,float('inf')):continue
                self.current=node
                if self.goal(node.state):
                    self.states,self.solution=path(node);self.status='found';break
                if self.method=='ids' and node.depth>=self.limit:
                    self.cutoff=True;continue
                if self.expanded>=self.max_expanded:
                    self.status='expansion_limit';break
                self.expanded+=1;self.closed.add(node.state)
                children=[]
                for action,state,cost in self.successors(node.state):
                    self.generated+=1
                    child=Node(state,node,action,node.cost+cost,node.depth+1)
                    value=self._value(child);old=self.best.get(state)
                    if old is not None:
                        if self.method in ('bfs','dfs','greedy') or value>=old:continue
                        if state in self.closed:self.closed.remove(state);self.reopened+=1
                    self.best[state]=value;children.append(child)
                if self.method in ('dfs','ids'):children.reverse()
                for child in children:self._push(child)
                self.peak=max(self.peak,self.frontier_count())
        finally:self.compute_seconds+=time.perf_counter()-start_time
        return self.snapshot()

    def snapshot(self):
        return dict(status=self.status,expanded=self.expanded,generated=self.generated,
                    frontier=self.frontier_count(),frontier_peak=self.peak,reopened=self.reopened,
                    seconds=round(self.compute_seconds,4),depth=self.current.depth,g=round(self.current.cost,5),
                    h=round(self.h(self.current.state),5),preview=self.current.state,
                    iteration=self.iteration,depth_limit=self.limit,
                    actions=self.solution if self.status=='found' else [],
                    path=self.states if self.status=='found' else [])
