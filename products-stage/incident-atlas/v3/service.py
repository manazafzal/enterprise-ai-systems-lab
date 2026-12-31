"""Owned, local-only service fixture. No external targets or production remediation."""

from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request
from urllib.error import HTTPError
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult, SimpleSpanProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace.sampling import ALWAYS_ON
from opentelemetry.trace import Status, StatusCode
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
import sys, json, re
from hashlib import sha256

SERVICE = sys.argv[1]
HOME = Path(sys.argv[2])
assert re.fullmatch(r's\d\d', SERVICE) and 0 <= int(SERVICE[1:]) < 20
IDX = int(SERVICE[1:])
EXPORT = HOME / f'{SERVICE}.jsonl'
PROP = TraceContextTextMapPropagator()
OPENER = build_opener(ProxyHandler({}))


def state_digest(state):
    return sha256(json.dumps(state, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def state():
    return json.loads((HOME / 'state.json').read_text())


class JSONExporter(SpanExporter):
    def export(self, spans):
        with EXPORT.open('a', encoding='utf-8') as f:
            for s in spans:
                r = {
                    'trace_id': f'{s.context.trace_id:032x}',
                    'span_id': f'{s.context.span_id:016x}',
                    'parent_id': f'{s.parent.span_id:016x}' if s.parent else None,
                    'service': SERVICE,
                    'operation': 'fixture_request',
                    'start_ns': s.start_time,
                    'end_ns': s.end_time,
                    'status': s.status.status_code.name,
                    'attributes': dict(s.attributes),
                }
                f.write(json.dumps(r, separators=(',', ':')) + '\n')
        return SpanExportResult.SUCCESS


provider = TracerProvider(resource=Resource.create({'service.name': SERVICE}), sampler=ALWAYS_ON)
provider.add_span_processor(SimpleSpanProcessor(JSONExporter()))
tracer = provider.get_tracer('incident-atlas-fixture', '3.0.0')


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        # Ordered operations are confined to a resettable owned local fixture.
        if self.path != '/fixture-transition' or SERVICE not in ('s02', 's04', 's14', 's07'):
            self.send_error(404)
            return
        config = json.loads((HOME / 'runtime.json').read_text())
        if config.get('mode') != 'stateful' or self.headers.get('x-atlas-trial') != config['trial']:
            self.send_error(400)
            return
        before = state()
        after = dict(before)
        after['revision'] += 1
        # These intentionally abstract state transitions are fictional.
        if SERVICE == 's02':
            after['schema_ready'] = True
        elif SERVICE == 's04':
            after['cache_ready'] = before['schema_ready']
        elif SERVICE == 's14':
            after['worker_ready'] = before['schema_ready'] and before['cache_ready']
        elif SERVICE == 's07':
            # The extra operation invalidates readiness: success is not monotonic in action sets.
            after['cache_ready'] = False
            after['worker_ready'] = False
        tmp = HOME / 'state.next'
        tmp.write_text(json.dumps(after))
        tmp.replace(HOME / 'state.json')
        data = json.dumps(
            {
                'service': SERVICE,
                'before_sha256': state_digest(before),
                'after_sha256': state_digest(after),
                'revision': after['revision'],
            }
        ).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path != '/fixture':
            self.send_error(404)
            return
        config = json.loads((HOME / 'runtime.json').read_text())
        trial = self.headers.get('x-atlas-trial')
        if trial != config['trial']:
            self.send_error(400)
            return
        status = 200
        visited = [SERVICE]
        context = PROP.extract({k.lower(): v for k, v in self.headers.items()})
        with tracer.start_as_current_span(
            'fixture_request', context=context, kind=trace.SpanKind.SERVER
        ) as span:
            span.set_attribute('atlas.fixture_trial', trial)
            span.set_attribute('atlas.route', IDX // 5)
            failure = SERVICE in config['faults'] and SERVICE not in config['repairs']
            if config.get('mode') == 'alternative':
                actions = set(config['repairs'])
                failure = SERVICE == 's02' and not ('s02' in actions or {'s04', 's14'} <= actions)
            if config.get('mode') == 'stateful':
                current = state()
                checks = {'s02': 'schema_ready', 's04': 'cache_ready', 's14': 'worker_ready'}
                failure = SERVICE in checks and not current[checks[SERVICE]]
            if (
                config['flaky'] == SERVICE
                and config['repeat'] % 2 == 0
                and SERVICE not in config['repairs']
            ):
                failure = True
            if failure:
                # Locally injected deterministic computation error, not a security exploit.
                try:
                    int('fixture-not-an-integer')
                except ValueError:
                    status = 500
                    span.set_attribute('atlas.error_kind', 'local_validation')
            elif IDX % 5 != 4:
                next_service = f's{IDX+1:02d}'
                port = config['ports'][next_service]
                headers = {'x-atlas-trial': trial}
                PROP.inject(headers)
                req = Request(f'http://127.0.0.1:{port}/fixture', headers=headers)
                try:
                    try:
                        res = OPENER.open(req, timeout=2)
                    except HTTPError as exc:
                        res = exc
                    with res:
                        child = json.loads(res.read(2048))
                        child_code = res.code
                    visited.extend(child['visited'])
                    if child_code != 200:
                        status = 503
                        span.set_attribute('atlas.error_kind', 'dependency')
                except (OSError, ValueError, KeyError, TimeoutError):
                    status = 503
                    span.set_attribute('atlas.error_kind', 'transport_unknown')
            span.set_status(Status(StatusCode.OK if status == 200 else StatusCode.ERROR))
            span.set_attribute('http.response.status_code', status)
        data = json.dumps({'visited': visited, 'status': status}).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


srv = HTTPServer(('127.0.0.1', 0), Handler)
(HOME / f'{SERVICE}.port').write_text(str(srv.server_address[1]))
try:
    srv.serve_forever(poll_interval=0.05)
finally:
    provider.shutdown()
    srv.server_close()
