# Search Tree Classroom — CSC 309

A standalone Python project for showing how a city graph unfolds into a search tree. The Python engine performs the search; a local browser UI draws the graph, tree and frontier. Everything runs offline after installation. No pip packages, build tools or cloud services are needed.

## Run

Requires **Python 3.10 or newer** and a modern browser (Edge, Chrome, Firefox or Safari).

Extract this ZIP, open a terminal in `SearchTreeClassroom`, then run:

```bash
python run.py
```

On Windows, `py run.py` also works. On macOS/Linux, you may need `python3 run.py`.
A browser tab opens automatically. Keep the terminal open. Press Ctrl+C there to stop the app. If the browser does not open, copy the local address printed in the terminal.

```bash
python run.py --map 2 --method bfs --mode tree
python run.py --map 8 --method astar --mode graph
python run.py --map 8 --method astar --mode graph --no-reopen
python run.py --method astar --heuristic zero
python run.py --node-limit 3000
python run.py --port 8765 --no-browser
```

The default port is chosen automatically to avoid collisions. The server listens only on `127.0.0.1`. One process holds one shared classroom session: multiple tabs connected to it share the run. Start another process for an independent session.

You can also edit **explore.py** and run `python explore.py`.

## Classroom controls

1. Choose one of ten maps. **S** is the start and **G** the goal. Arrows indicate legal travel directions; road labels are costs. Map geometry is illustrative, not proportional to cost.
2. Choose BFS, DFS, iterative deepening, UCS, greedy best-first or A*.
3. Select **Tree search** or **Graph search**.
4. Press **Next step** to select the next frontier node. A non-goal node generates its successors. A selected goal ends the search without expansion.
5. Press **Reset** to return to a single S node with the current settings.

Changing map, method, mode, heuristic, reopening or node limit resets the run. Reopening only affects UCS/A* graph search; its control is disabled otherwise.

- **Space**: next; **R**: reset (when focus is not on a form control).
- Click a tree node or frontier chip to inspect its path and highlight that route on the graph.
- Click a city to see its outgoing roads.
- Drag the tree to pan; scroll or use +/− to zoom; **Fit** fits the whole visible tree.
- **Follow selection** keeps small trees fitted while nodes remain readable; for larger trees it follows the selected node instead of continually shrinking the drawing.
- **Show rejected paths** controls whether rejected grey children remain visible. Superseded nodes stay visible to explain earlier work.
- Use the browser's full-screen mode for classroom projection.

## What is being displayed?

A city is a **state**. A tree node is a **path ending at a city**. Different nodes can therefore show the same city letter. Each node has a unique ID (#0, #1, …), depth d, path cost g, and heuristic h. A* also displays f = g + h.

- Teal: waiting on the frontier.
- Blue: expanded.
- Gold outline: selected for inspection or the latest step.
- Green: final solution path.
- Grey dashed: rejected duplicate/inferior path, or a superseded frontier entry.
- Purple: depth cutoff during iterative deepening.

The frontier is shown in **actual next-removal order**. Children are generated alphabetically. DFS reverses insertion into its stack so A is explored before B. Equal cost/heuristic priorities use insertion order. A grey rejected child belongs to the visible teaching trace, but **not to the live frontier**.

The root is present before the first click. It is not counted as a generated successor. Expanded counts exclude the final selected goal and IDS cutoffs. Generated counts include candidates rejected by graph-search checks. Reopened counts improved paths to previously expanded states. The log also reports frontier peak.

## Tree search versus graph search

**Tree search** retains every path, including returns to the previous city and cycles. It deliberately has no path-cycle pruning, so a DFS run can follow a cycle forever in principle. The display node limit stops growth safely (default 1,500 nodes). A limit stop is not proof that the problem has no solution. Raise the limit and reset, or compare with graph search.

**Graph search** uses city identity to recognise repeated states:

- BFS, DFS and greedy: keep the first discovered path to a city. This is sufficient for BFS minimum-move search with equal costs; it does not make DFS or greedy optimal.
- UCS and A*: retain the lowest g found for each city. An improved frontier entry supersedes the older entry. With reopening enabled, an improved closed state goes back onto the frontier. Non-improving candidates are rejected.
- Iterative deepening: duplicate records reset each pass. A shallower path can replace a deeper one because it has more remaining depth allowance. This is depth dominance, not cost dominance.

Disabling reopening on map 08 is an intentional incorrect-for-this-heuristic variant of A* graph search. It demonstrates the distinction between admissibility and consistency, not a recommended implementation.

The closed set is shown separately from discovered states. The engine uses best-path records and stale-entry removal to make the live frontier explicit. Previously expanded tree nodes remain visible even if a new path reopens their city.

## Iterative deepening

The first pass has limit 0. A click at a non-goal depth limit marks that node as a cutoff, without generating children. Once the pass finishes, the next click increases the limit and replaces the visible tree with a fresh root. Goal testing happens before the cutoff test. Counters and step log remain cumulative across passes; visible-node counts and duplicate records belong to the current pass.

## Ten maps and suggested demonstrations

| Map | Demonstration |
|---|---|
| 01 Two routes | Basic expansion and frontier order |
| 02 Shared destination | The same C appears twice; graph search rejects the second path |
| 03 Deep detour | BFS: 2 moves; DFS: 5 moves |
| 04 Cheap long route | BFS returns cost 10; UCS returns cost 3 |
| 05 The roundabout | DFS tree cycles; graph search avoids re-expanding repeated states |
| 06 Greedy trap | Greedy cost 9; UCS and A* cost 4 |
| 07 Better path discovered | A frontier C of cost 7 is superseded by C of cost 3 |
| 08 Reopening matters | A* graph with reopening: cost 5; without reopening: cost 6 |
| 09 Two-way streets | Immediate return paths appear in tree search |
| 10 Crossroads | Larger network, converging routes and cycles |

All costs are positive. The supplied heuristics are admissible. All maps except 08 also have consistent heuristics. These are stored teaching estimates, not computations performed by the search algorithm. Choosing h = 0 makes A* behave like UCS with the same tie-breaking. BFS, DFS and IDS display h but do not use it.

## Where to edit the code

```text
run.py                       Command-line options and launch
explore.py                   Editable starting configuration
search_lab/maps.py           Ten maps, coordinates, roads, heuristics
search_lab/engine.py          Node, SearchSession, step and duplicate rules
search_lab/server.py          Local HTTP server and session endpoints
search_lab/static/index.html UI structure and help
search_lab/static/style.css  Dark theme and responsive layout
search_lab/static/app.js     SVG drawing, tree layout, zoom and controls
tests/test_engine.py         Search correctness checks
```

To add a map, create a `RoadMap` entry with S/G, normalised display positions, directed `(source, destination, cost)` edges, and a heuristic value for every city. To represent a two-way road, add both directed edges. The delivered command-line map choices are 1–10; update that range if you add more maps. The browser dropdown reads all maps automatically.

The engine is usable without the UI:

```python
from search_lab import SearchSession

session = SearchSession(map_index=1, method='bfs', mode='graph')
while session.status not in ('goal', 'failure', 'limit'):
    snapshot = session.step()
    print(snapshot['message'])
```

For a new search method, change frontier ordering in `ordered_frontier()` and define the appropriate duplicate rule in `_accept()`. Keep those concepts separate: frontier ordering is not itself a repeated-state policy.

## Verification

Run from the project folder:

```bash
python -m unittest discover -s tests -v
```

Tests cover expansion semantics, visible duplicates, BFS/DFS differences, weighted costs, stale frontier entries, A* reopening, cycle limits, IDS depth guarantees on all maps, admissibility/consistency, and A*/UCS agreement. The app is designed for small teaching examples, not large search benchmarks.
