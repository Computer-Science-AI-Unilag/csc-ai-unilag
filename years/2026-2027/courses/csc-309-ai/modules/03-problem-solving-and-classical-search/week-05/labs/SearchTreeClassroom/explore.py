"""Edit this runner to set the starting classroom demonstration."""
from search_lab.server import serve

if __name__ == '__main__':
    serve(map_index=1,       # 0..9; 1 means the shared-destination diamond
          method='bfs',     # bfs, dfs, ids, ucs, greedy, astar
          mode='tree',      # tree or graph
          heuristic='map',  # map or zero
          reopen=True,
          node_limit=1500)
