"""Loopback read-only synthetic document exception lab. No posting or egress."""

import json, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from cases import POS, NEG, scenario
from reconcile import analyze

ROOT = Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):
    def send(self, body, status=200, mime='application/json'):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header(
            'Content-Security-Policy',
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == '/':
            return self.send(
                (ROOT / 'web/index.html').read_bytes(), mime='text/html; charset=utf-8'
            )
        if self.path == '/app.js':
            return self.send((ROOT / 'web/app.js').read_bytes(), mime='text/javascript')
        if self.path == '/api/cases':
            return self.send({'cases': POS + NEG})
        m = re.fullmatch(r'/api/case/([a-z_]+)', self.path)
        if m and m[1] in POS + NEG:
            return self.send({'documents': scenario(m[1])})
        self.send({'error': 'not found'}, 404)

    def do_POST(self):
        if self.path != '/api/analyze':
            return self.send({'error': 'not found'}, 404)
        try:
            n = int(self.headers.get('Content-Length', '0'))
            assert 0 < n <= 300000
            from reconcile import strict_object

            b = json.loads(self.rfile.read(n), object_pairs_hook=strict_object)
            assert type(b) is dict and set(b) == {'documents'}
            return self.send({k: analyze(b['documents'], k) for k in ('exact', 'erp', 'fuzzy')})
        except Exception:
            return self.send({'error': 'invalid bounded request'}, 400)

    def log_message(self, *args):
        pass


def start(port=8778):
    return ThreadingHTTPServer(('127.0.0.1', port), Handler)


if __name__ == '__main__':
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument('--port', type=int, default=8778)
    a = p.parse_args()
    s = start(a.port)
    print('Local-only UI: http://127.0.0.1:' + str(a.port), flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        s.server_close()
