from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse, json, threading
import core

ROOT = Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def allowed(self):
        return self.headers.get('Host') in (
            f'127.0.0.1:{self.server.server_port}',
            f'localhost:{self.server.server_port}',
        )

    def send(self, status, b, mime='application/json'):
        if isinstance(b, dict):
            b = core.canonical(b)
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header(
            'Content-Security-Policy',
            "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if not self.allowed():
            return self.send(403, {'error': 'host'})
        if self.path == '/health':
            return self.send(200, {'status': 'ok', 'version': core.VERSION, 'synthetic': True})
        if self.path == '/catalog':
            return self.send(
                200,
                {'contracts': core.CONTRACTS, 'identity': 'fixed fictional demo procurement role'},
            )
        if self.path == '/benchmark':
            return self.send(200, core.benchmark())
        if self.path in ('/', '/app.js', '/style.css'):
            n, m = {
                '/': ('index.html', 'text/html'),
                '/app.js': ('app.js', 'text/javascript'),
                '/style.css': ('style.css', 'text/css'),
            }[self.path]
            return self.send(200, (ROOT / 'static' / n).read_bytes(), m)
        return self.send(404, {'error': 'not found'})

    def do_POST(self):
        if not self.allowed():
            return self.send(403, {'error': 'host'})
        if self.path not in ('/run', '/portfolio', '/delta'):
            return self.send(404, {'error': 'not found'})
        if self.headers.get('Origin') and self.headers['Origin'] not in (
            f'http://127.0.0.1:{self.server.server_port}',
            f'http://localhost:{self.server.server_port}',
        ):
            return self.send(403, {'error': 'origin'})
        if self.headers.get('Transfer-Encoding'):
            return self.send(400, {'error': 'encoding'})
        try:
            n = int(self.headers.get('Content-Length', 0))
        except ValueError:
            return self.send(400, {'error': 'length'})
        if not 1 <= n <= 256:
            return self.send(413, {'error': 'request limit'})
        if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
            return self.send(415, {'error': 'json required'})

        def unique(pairs):
            d = {}
            for k, v in pairs:
                if k in d:
                    raise ValueError()
                d[k] = v
            return d

        try:
            j = json.loads(self.rfile.read(n), object_pairs_hook=unique)
            keys = (
                {'contract', 'old_valid_at', 'old_known_at', 'valid_at', 'known_at', 'as_of'}
                if self.path == '/delta'
                else {'valid_at', 'known_at', 'as_of'}
                | ({'contract'} if self.path == '/run' else set())
            )
            if not isinstance(j, dict) or set(j) != keys:
                raise ValueError()
            for k in ('valid_at', 'known_at', 'as_of'):
                core.dt(j[k])
            if self.path == '/delta':
                if j['contract'] not in core.CONTRACTS:
                    raise ValueError()
                current = (
                    {'tenant': 'demo', 'groups': (), 'epoch': 2}
                    if j['contract'] == 'revoked'
                    else None
                )
                return self.send(
                    200,
                    core.task_delta(
                        j['contract'],
                        j['old_valid_at'],
                        j['old_known_at'],
                        j['valid_at'],
                        j['known_at'],
                        j['as_of'],
                        current_auth=current,
                    ),
                )

            def run(c):
                # Fixed scenario fixture; no request-controlled identity or ACL. Simulate revocation after rank only for named synthetic contract.
                current = {'tenant': 'demo', 'groups': (), 'epoch': 2} if c == 'revoked' else None
                return core.solve(c, j['valid_at'], j['known_at'], j['as_of'], current_auth=current)

            if self.path == '/run':
                if j['contract'] not in core.CONTRACTS:
                    raise ValueError()
                return self.send(200, run(j['contract']))
            items = []
            for c in core.CONTRACTS:
                r = run(c)
                items.append(
                    {
                        'contract': c,
                        'decision': r['decision'],
                        'notice_deadline': r.get('notice_deadline'),
                        'owner': r.get('owner'),
                    }
                )
            return self.send(200, {'items': items, 'source': 'fictional, no notices sent'})
        except (TypeError, ValueError, OverflowError):
            return self.send(400, {'error': 'invalid predefined contract or date'})

    def log_message(self, *a):
        pass


def make_server(port=8769):
    return ThreadingHTTPServer(('127.0.0.1', port), Handler)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--port', type=int, default=8769)
    a = p.parse_args()
    s = make_server(a.port)
    print('ContractOps http://127.0.0.1:' + str(s.server_port), flush=True)
    s.serve_forever()
