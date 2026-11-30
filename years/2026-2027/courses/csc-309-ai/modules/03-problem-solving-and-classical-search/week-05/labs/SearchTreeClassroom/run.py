"""Run: python run.py   (opens the local UI in your browser)."""
import argparse
from search_lab.server import serve
from search_lab.engine import METHODS

def main():
    p=argparse.ArgumentParser(description='Step through graph-to-tree search in a local browser UI.')
    p.add_argument('--map',type=int,choices=range(1,11),default=2,help='Map number 1–10 (default: 2)')
    p.add_argument('--method',choices=METHODS,default='bfs')
    p.add_argument('--mode',choices=('tree','graph'),default='tree')
    p.add_argument('--heuristic',choices=('map','zero'),default='map')
    p.add_argument('--no-reopen',action='store_true',help='Demonstrate permanent closing in UCS/A* graph search')
    p.add_argument('--node-limit',type=int,default=1500)
    p.add_argument('--port',type=int,default=0,help='0 chooses a free local port')
    p.add_argument('--no-browser',action='store_true')
    args=p.parse_args()
    if not 50<=args.node_limit<=10000:p.error('--node-limit must be 50–10000')
    if not 0<=args.port<=65535:p.error('--port must be 0–65535')
    serve(port=args.port,open_browser=not args.no_browser,map_index=args.map-1,
          method=args.method,mode=args.mode,reopen=not args.no_reopen,
          heuristic=args.heuristic,node_limit=args.node_limit)

if __name__=='__main__':main()
