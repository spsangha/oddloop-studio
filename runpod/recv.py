# Tiny token-protected file drop for a RunPod render pod: PUT /up?t=TOKEN&n=name, GET /out?t=TOKEN&n=name, GET /status?t=TOKEN
import http.server, os, urllib.parse, shutil
T = os.environ['DROP_TOKEN']; WS = os.environ.get('KW_W', '/workspace'); W = WS + '/drop'; os.makedirs(W, exist_ok=True)
class H(http.server.BaseHTTPRequestHandler):
    def _ok(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if q.get('t', [''])[0] != T: self.send_response(403); self.end_headers(); return None
        return os.path.basename(q.get('n', ['x'])[0])
    def do_PUT(self):
        n = self._ok()
        if n is None: return
        L = int(self.headers['Content-Length']); p = os.path.join(W, n)
        with open(p + '.part', 'wb') as f:
            while L > 0:
                b = self.rfile.read(min(L, 1 << 20)); f.write(b); L -= len(b)
        os.replace(p + '.part', p); open(p + '.done', 'w').close()
        self.send_response(200); self.end_headers(); self.wfile.write(b'ok\n')
    def do_GET(self):
        n = self._ok()
        if n is None: return
        if self.path.startswith('/status'): p = WS + '/status.txt'
        else: p = WS + '/out/' + n
        if not os.path.exists(p): self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header('Content-Length', str(os.path.getsize(p))); self.end_headers()
        with open(p, 'rb') as f: shutil.copyfileobj(f, self.wfile)
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(('0.0.0.0', int(os.environ.get('KW_PORT', '8000'))), H).serve_forever()
