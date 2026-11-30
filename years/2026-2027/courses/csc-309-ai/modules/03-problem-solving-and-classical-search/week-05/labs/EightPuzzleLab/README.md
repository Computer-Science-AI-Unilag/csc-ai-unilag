# 8-Puzzle Lab — CSC 309

A standalone Python project with an offline browser UI. Humans can slide tiles; six search algorithms can plan a solution, show their imagined states, and animate the final plan. No third-party Python packages are required.

## Run

Install Python 3.10 or newer. Extract the ZIP, open a terminal inside `EightPuzzleLab`, then run:

```bash
python run.py
```

On Windows, `py run.py` also works; on macOS/Linux, you may use `python3 run.py`. Your browser opens automatically. Keep the terminal open. Ctrl+C stops the server. If needed, copy the printed local URL into a modern browser.

```bash
python run.py --preset 3
python run.py --port 8766 --no-browser
python -m unittest discover -s tests -v
```

`--preset` accepts 1–5. By default the server selects a free local port. It listens only on 127.0.0.1. One server process holds one shared game; use separate processes for independent sessions.

## Playing and solving

- Click a tile beside the blank. Arrow keys move the **blank**, not the numbered tile. Keyboard shortcuts apply when a form control or button is not focused; click the background first if necessary.
- Choose one of five boards, or expand **Shuffle or enter your own board**. Shuffling performs legal moves from the goal and accepts a repeatable random seed. Shuffle length is not an optimal-depth claim.
- A custom board is a row-major JSON array containing 0–8 exactly once. Zero is the blank. Odd inversion parity is reported as unsolvable; search is blocked for those boards.
- Choose BFS, DFS, iterative deepening, UCS, greedy best-first or A*. Heuristics: Manhattan, misplaced numbered tiles, or zero.
- **Search step** selects one search entry. **Solve & animate** runs search, then executes the complete plan using animated tile slides.
- The large board is the actual game. The smaller board is the latest selected imagined state. Planning never moves the actual tiles.
- Choose one selection per frame to inspect each selected state. Faster modes show the last selection of each batch of up to 50 or 500; stale priority entries may be skipped within a batch.
- **Pause** preserves planning or execution progress. **Stop** invalidates the plan and preserves the current game board. **Reset** restores the loaded starting board. After Stop, Solve starts a fresh search from the current board.
- Changing method or heuristic stops the previous plan. Tile-move delay can change live. Search budgets apply when a new search begins.

## Algorithm behaviour

All methods use graph-search repeated-state handling. BFS/DFS/greedy retain the first discovered path. UCS/A* retain cheaper paths, skip stale queue entries and reopen improved closed states. Iterative deepening resets records for each depth-limited pass and accepts shallower improvements within a pass. Successor order is U, R, D, L; DFS explores in that order. Priority ties use insertion order. The goal is tested on removal before expansion or depth cutoff.

Each slide costs 1. BFS, IDS, UCS and A* with the supplied admissible heuristics find minimum-move plans. DFS and greedy may return longer plans. Manhattan and misplaced-tile counts exclude the blank. The two-move preset produces a 28-move DFS solution under the fixed ordering, illustrating why finding a solution is not the same as finding a shortest one.

Default budgets: 100,000 expansions and 15 compute seconds, adjustable in the UI. Limits protect interactive demonstrations; reaching a limit is **not** a claim of unsolvability. Limits can be increased up to 1,000,000 expansions and 120 seconds. DFS/BFS/IDS may require substantial memory on difficult boards. A* with Manhattan is a useful starting point for the 31-move challenge.

Compute time includes search work, not network transfer, drawing, deliberate playback delays or tile animation. Expanded excludes goals/cutoffs; generated includes candidate successors before duplicate filtering. Frontier counts include pending stale priority entries. IDS counters remain cumulative across passes. The plan text truncates after 500 actions, but the complete plan remains available for execution.

## Code map

- `run.py`: command-line launcher.
- `lab/model.py`: board validation, inversion parity, successors, heuristics, shuffle and game state.
- `lab/search.py`: algorithm-neutral incremental search and frontier rules.
- `lab/server.py`: local HTTP host using Python's standard library.
- `lab/static/`: HTML, CSS and JavaScript presentation/animation.
- `tests/test_lab.py`: model and search correctness tests.
- `docs/Search_Problem.pdf`: lecture-ready problem formulation.

The board is a tuple, for example `(1,2,3,4,0,6,7,5,8)`. The goal is `(1,2,3,4,5,6,7,8,0)`. Search paths use parent-linked nodes; board identity is the duplicate-detection key. This project has its own copy of all required code and does not depend on the other labs.
