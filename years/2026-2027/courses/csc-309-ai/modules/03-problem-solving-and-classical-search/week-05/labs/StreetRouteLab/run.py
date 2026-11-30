import argparse
from lab.server import serve
from lab.model import CITIES
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Launch the standalone classroom lab in a local browser.')
    p.add_argument('--preset',type=int,choices=range(1,len(CITIES)+1),default=6)
    p.add_argument('--port',type=int,default=0,help='0 chooses a free local port')
    p.add_argument('--no-browser',action='store_true')
    a=p.parse_args()
    if not 0<=a.port<=65535:p.error('Port must be 0–65535')
    serve(a.port,a.preset-1,not a.no_browser)
