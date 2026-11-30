"""Search state = (position, remaining food). Paths with equal positions can differ.
BFS/UCS/A* are graph searches: repeated states are pruned, not re-expanded blindly.
"""
from collections import deque
from heapq import heappush, heappop
from itertools import count
import time
from .base import manhattan
from ..core import neighbors

class SearchStopped(RuntimeError):
    pass


def mst_food(foods):
    if not foods:
        return 0
    remaining = set(foods)
    first = min(remaining)
    remaining.remove(first)
    best = {p: manhattan(first,p) for p in remaining}
    total = 0
    while remaining:
        nxt = min(remaining, key=lambda p: (best[p],p))
        total += best[nxt]
        remaining.remove(nxt)
        for p in remaining:
            best[p] = min(best[p], manhattan(nxt,p))
    return total


def estimate(state, kind='mst', cache=None):
    pos, foods = state
    if not foods:
        return 0
    nearest = min(manhattan(pos,f) for f in foods)
    if kind == 'nearest':
        return nearest
    if kind == 'zero':
        return 0
    if cache is None:
        return nearest + mst_food(foods)
    if foods not in cache:
        cache[foods] = mst_food(foods)
    return nearest + cache[foods]


def reconstruct(parent, state):
    actions = []
    while parent[state] is not None:
        state, action = parent[state]
        actions.append(action)
    return list(reversed(actions))


def depth_plan(grid, position, foods, method='dfs', max_expansions=200000,
               time_limit=15, cancel=None, visualise=None):
    """Explicit DFS frames avoid Python recursion limits.

    DFS closes states on discovery. IDS keeps only the current path's states,
    resets each pass, and tests goals before applying the depth cutoff.
    No global visited table is retained by IDS, preserving depth-first memory.
    """
    start = (tuple(position), frozenset(map(tuple, foods)))
    began = time.perf_counter()
    visual_seconds = 0.0
    expanded = generated = 0
    peak = 1
    limit = 0 if method == 'ids' else None
    iterations = 0

    def budget():
        if cancel is not None and cancel.is_set():
            raise SearchStopped('Planning cancelled.')
        if time.perf_counter() - began - visual_seconds >= time_limit:
            raise SearchStopped('Search time budget reached; no complete plan claimed.')

    while True:
        iterations += 1
        if method == 'ids':
            print(f'[ids/zero] pass {iterations}, depth limit {limit}', flush=True)
        # Each frame is [state, iterator or None]. Actions connect the frames.
        frames = [[start, None]]
        actions = []
        active = {start}
        discovered = {start} if method == 'dfs' else None
        cutoff = False
        while frames:
            budget()
            state, children = frames[-1]
            if children is None:
                if visualise is not None:
                    before = time.perf_counter()
                    visualise(list(actions))
                    visual_seconds += time.perf_counter() - before
                    budget()
                if not state[1]:
                    stats = dict(status='goal', expanded=expanded, generated=generated,
                                 frontier_peak=peak, frontier_kind='active DFS frames',
                                 seconds=round(time.perf_counter()-began-visual_seconds,4),
                                 plan_length=len(actions), iterations=iterations)
                    if method == 'ids': stats['depth_limit'] = limit
                    print(f'[{method}/zero] {stats}', flush=True)
                    return list(actions), stats
                if method == 'ids' and len(actions) == limit:
                    cutoff = True
                    frames.pop(); active.remove(state)
                    if actions: actions.pop()
                    continue
                if expanded >= max_expansions:
                    raise SearchStopped('Search expansion budget reached; no complete plan claimed.')
                expanded += 1
                frames[-1][1] = iter(neighbors(grid, state[0]))
                children = frames[-1][1]
            try:
                action, pos = next(children)
            except StopIteration:
                frames.pop(); active.remove(state)
                if actions: actions.pop()
                continue
            generated += 1
            nxt = (pos, state[1] - {pos})
            if nxt in active or (discovered is not None and nxt in discovered):
                continue
            if discovered is not None: discovered.add(nxt)
            active.add(nxt)
            actions.append(action)
            frames.append([nxt, None])
            peak = max(peak, len(frames))
        if method == 'dfs' or not cutoff:
            raise SearchStopped('No route collects all remaining food.')
        limit += 1


def full_plan(grid, position, foods, method='astar', heuristic='mst',
              max_expansions=200000, time_limit=15, cancel=None, visualise=None):
    if method in ('dfs', 'ids'):
        return depth_plan(grid, position, foods, method, max_expansions, time_limit, cancel, visualise)
    start_time = time.perf_counter()
    visual_seconds = 0.0
    start = (tuple(position), frozenset(map(tuple,foods)))
    costs, parent = {start: 0}, {start: None}
    serial = count()
    cache = {}
    queue = deque([start])
    heap = [(estimate(start,heuristic,cache),next(serial),0,start)]
    expanded = generated = 0
    peak = 1
    def report(status, length=0):
        stats = dict(status=status,expanded=expanded,generated=generated,frontier_peak=peak,
                     seconds=round(time.perf_counter()-start_time-visual_seconds,4),plan_length=length)
        print(f'[{method}/{heuristic}] {stats}', flush=True)
        return stats
    while queue if method == 'bfs' else heap:
        if (cancel is not None and cancel.is_set()) or expanded >= max_expansions or time.perf_counter()-start_time-visual_seconds >= time_limit:
            report('cancelled/limit')
            raise SearchStopped('Search cancelled or budget reached; no complete plan claimed.')
        if method == 'bfs':
            state = queue.popleft()
            g = costs[state]
        else:
            _,_,g,state = heappop(heap)
            if costs.get(state) != g:
                continue
        if visualise is not None:
            before = time.perf_counter()
            visualise(reconstruct(parent, state))
            visual_seconds += time.perf_counter() - before
            if cancel is not None and cancel.is_set():
                raise SearchStopped('Planning cancelled.')
        if not state[1]:
            actions = reconstruct(parent,state)
            return actions, report('goal',len(actions))
        expanded += 1
        if expanded % 5000 == 0:
            print(f'  expanded={expanded:,}; frontier={len(queue) if method == "bfs" else len(heap):,}',flush=True)
        for action, pos in neighbors(grid,state[0]):
            generated += 1
            nxt = (pos,state[1]-{pos})
            ng = g+1
            if ng >= costs.get(nxt,float('inf')):
                continue
            costs[nxt] = ng
            parent[nxt] = (state,action)
            if method == 'bfs':
                queue.append(nxt)
            else:
                heappush(heap,(ng+estimate(nxt,heuristic,cache),next(serial),ng,nxt))
        peak = max(peak,len(queue) if method == 'bfs' else len(heap))
    report('unreachable')
    raise SearchStopped('No route collects all remaining food.')


def horizon_plan(grid, position, foods, depth=10, heuristic='mst', beam_width=None,
                 max_expansions=50000, time_limit=5, cancel=None, visits=None, visualise=None):
    """Search up to depth; prefer more food, then a smaller remaining estimate.
    Exhaustive here means all non-cyclic state paths up to depth within the budget.
    Beam mode keeps only the best width candidates at each depth (approximate).
    """
    began = time.perf_counter()
    visual_seconds = 0.0
    start = (tuple(position),frozenset(map(tuple,foods)))
    layer = [(start,[],frozenset({start}))]
    best = None
    expanded = generated = 0
    peak = 1
    cache = {}
    visits = visits or {}
    def rank(item):
        state, path, _ = item
        return (len(state[1]),estimate(state,heuristic,cache)+2*visits.get(state[0],0),len(path),tuple(path))
    cutoff = False
    for _ in range(depth):
        next_layer = []
        for state,path,seen in layer:
            if cancel is not None and cancel.is_set():
                raise SearchStopped('Planning cancelled.')
            if expanded >= max_expansions or time.perf_counter()-began-visual_seconds >= time_limit:
                cutoff = True
                break
            if visualise is not None:
                before = time.perf_counter()
                visualise(path)
                visual_seconds += time.perf_counter() - before
                if cancel is not None and cancel.is_set():
                    raise SearchStopped('Planning cancelled.')
            expanded += 1
            for action,pos in neighbors(grid,state[0]):
                generated += 1
                nxt = (pos,state[1]-{pos})
                if nxt in seen:
                    continue
                item = (nxt,path+[action],seen|{nxt})
                if not nxt[1]:
                    stats = dict(status='goal',expanded=expanded,generated=generated,frontier_peak=peak,seconds=round(time.perf_counter()-began-visual_seconds,4),plan_length=len(item[1]))
                    print(f'[replan] {stats}',flush=True)
                    return item[1],stats
                next_layer.append(item)
                if best is None or rank(item)<rank(best):
                    best = item
        peak = max(peak,len(next_layer))
        if cutoff or not next_layer:
            break
        next_layer.sort(key=rank)
        layer = next_layer if beam_width is None else next_layer[:beam_width]
    actions = best[1] if best else ['S']
    stats = dict(status='budget' if cutoff else 'horizon',expanded=expanded,generated=generated,
                 frontier_peak=peak,seconds=round(time.perf_counter()-began-visual_seconds,4),plan_length=len(actions))
    print(f'[replan] {stats}',flush=True)
    return actions,stats
