"""Run with Python 3.10+. Local server; never expose directly to the internet."""
import json, os, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from collector import DATA, BASE, update, read
lock=threading.Lock()
def collect():
    if not lock.acquire(blocking=False): return False
    try: update();return True
    finally: lock.release()
def worker():
    while True:
        try: collect()
        except Exception as e: print('Erro:',e,flush=True)
        time.sleep(1800)
class Handler(BaseHTTPRequestHandler):
    def send(self,status,kind,body):
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(body)
    def do_GET(self):
        p=self.path.split('?')[0]
        if p in ('/','/index.html'): self.send(200,'text/html; charset=utf-8',(BASE/'index.html').read_bytes())
        elif p=='/data.json': self.send(200,'application/json; charset=utf-8',json.dumps(read(),ensure_ascii=False).encode())
        elif p=='/api/status': self.send(200,'application/json',json.dumps({'local':True,'collecting':lock.locked()}).encode())
        else: self.send(404,'text/plain',b'Not found')
    def do_POST(self):
        if self.path!='/api/collect': self.send(404,'text/plain',b'Not found');return
        if self.headers.get('X-Radar-Request')!='collect': self.send(403,'text/plain',b'Forbidden');return
        if not lock.locked(): threading.Thread(target=collect,daemon=True).start()
        self.send(202,'application/json',b'{"queued":true}')
if __name__=='__main__':
    server=ThreadingHTTPServer((os.getenv('RADAR_HOST','127.0.0.1'),8765),Handler)
    threading.Thread(target=worker,daemon=True).start()
    print('http://127.0.0.1:8765',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
