"""Loopback-only standard-library web server. No external packages or services."""
import json
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .engine import SearchSession, METHODS
from .maps import MAPS

STATIC=Path(__file__).with_name('static')

class LabServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,port,config):
        super().__init__(('127.0.0.1',port),Handler)
        self.token=secrets.token_urlsafe(24)
        self.session=SearchSession(**config)
        self.lock=threading.Lock()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,code,data,kind='application/json'):
        body=json.dumps(data).encode() if kind=='application/json' else data
        self.send_response(code);self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:")
        self.end_headers();self.wfile.write(body)

    def do_GET(self):
        route=urlsplit(self.path).path
        if route=='/api/bootstrap':
            with self.server.lock:
                return self.send(200,dict(token=self.server.token,maps=[m.as_dict() for m in MAPS],state=self.server.session.snapshot()))
        assets={'/':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css'),'/app.js':('app.js','text/javascript')}
        if route not in assets:return self.send(404,{'error':'Not found'})
        name,mime=assets[route];self.send(200,(STATIC/name).read_bytes(),mime)

    def do_POST(self):
        if self.headers.get('X-Lab-Token')!=self.server.token:
            return self.send(403,{'error':'Reload the app to reconnect.'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<=size<=8192:raise ValueError('Request too large.')
            data=json.loads(self.rfile.read(size) or b'{}')
            with self.server.lock:
                route=urlsplit(self.path).path
                if route=='/api/reset':self.server.session=SearchSession(**data)
                elif route=='/api/next':self.server.session.step()
                else:return self.send(404,{'error':'Not found'})
                self.send(200,self.server.session.snapshot())
        except (ValueError,TypeError,json.JSONDecodeError) as exc:
            self.send(400,{'error':str(exc)})


def serve(port=0,open_browser=True,**config):
    server=LabServer(port,config)
    url=f'http://127.0.0.1:{server.server_port}'
    print(f'Search Tree Classroom\nOpen {url}\nCtrl+C stops the server.',flush=True)
    if open_browser:threading.Timer(.5,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:print('\nStopped.')
    finally:server.server_close()
