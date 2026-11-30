"""Local browser host; only Python standard library required."""
import json,secrets,threading,webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .model import Model
STATIC=Path(__file__).with_name('static')
class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,port=0,preset=0):
        super().__init__(('127.0.0.1',port),Handler)
        self.model=Model(preset);self.lock=threading.Lock();self.token=secrets.token_urlsafe(24)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,code,body,mime='application/json'):
        if mime=='application/json':body=json.dumps(body).encode()
        self.send_response(code);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'")
        self.end_headers();self.wfile.write(body)
    def do_GET(self):
        route=urlsplit(self.path).path
        if route=='/api/state':
            with self.server.lock:return self.send(200,dict(token=self.server.token,state=self.server.model.snapshot()))
        names={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
        if route not in names:return self.send(404,{'error':'Not found'})
        name,mime=names[route];self.send(200,(STATIC/name).read_bytes(),mime)
    def do_POST(self):
        if self.headers.get('X-Lab-Token')!=self.server.token:return self.send(403,{'error':'Reload this page to reconnect.'})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<=size<=12000:raise ValueError('Request too large')
            data=json.loads(self.rfile.read(size) or b'{}')
            route=urlsplit(self.path).path.removeprefix('/api/')
            with self.server.lock:result=self.server.model.command(route,data)
            self.send(200,result)
        except (ValueError,TypeError,KeyError,IndexError) as e:self.send(400,{'error':str(e)})
def serve(port=0,preset=0,open_browser=True):
    server=Server(port,preset);url=f'http://127.0.0.1:{server.server_port}'
    print(f'Classroom lab\nOpen {url}\nCtrl+C stops the server.',flush=True)
    if open_browser:threading.Timer(.5,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
