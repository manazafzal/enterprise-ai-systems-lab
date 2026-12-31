"""Actual isolated process and HTTP runner. Known fixture faults stay inside runner."""

from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request
from urllib.error import HTTPError
import tempfile, subprocess, sys, time, json, uuid, os
from hashlib import sha256

SERVICES = tuple(f's{i:02d}' for i in range(20))
ROUTES = tuple(SERVICES[i : i + 5] for i in range(0, 20, 5))
OPENER = build_opener(ProxyHandler({}))


class Cluster:
    def __enter__(self):
        self.temp = tempfile.TemporaryDirectory(prefix='atlas-owned-http-')
        self.home = Path(self.temp.name)
        self.processes = []
        try:
            for s in SERVICES:
                with (self.home / f'{s}.stderr').open('w') as err:
                    self.processes.append(
                        subprocess.Popen(
                            [
                                sys.executable,
                                str(Path(__file__).with_name('service.py')),
                                s,
                                str(self.home),
                            ],
                            stdout=subprocess.DEVNULL,
                            stderr=err,
                        )
                    )
            deadline = time.monotonic() + 15
            while not all((self.home / f'{s}.port').exists() for s in SERVICES):
                if time.monotonic() > deadline or any(p.poll() is not None for p in self.processes):
                    raise RuntimeError('local process startup failed')
                time.sleep(0.02)
            self.ports = {s: int((self.home / f'{s}.port').read_text()) for s in SERVICES}
            assert len(set(self.ports.values())) == 20
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, *_):
        for p in self.processes:
            if p.poll() is None:
                p.terminate()
        for p in self.processes:
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
        self.temp.cleanup()

    @staticmethod
    def digest(value):
        return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

    def _execute(self, cfg, mask=(), actions=None):
        # Each probe creates a fresh fixture state, atomically, and clears trace export.
        initial = {
            'schema_ready': False,
            'cache_ready': False,
            'worker_ready': False,
            'revision': 0,
        }
        state_path = self.home / 'state.new'
        state_path.write_text(json.dumps(initial))
        state_path.replace(self.home / 'state.json')
        initial_read = json.loads((self.home / 'state.json').read_text())
        reset_sha = self.digest(initial_read)
        expected_reset = self.digest(initial)
        if reset_sha != expected_reset:
            raise RuntimeError('fixture reset mismatch')
        path = self.home / 'runtime.new'
        path.write_text(json.dumps(cfg))
        path.replace(self.home / 'runtime.json')
        for s in SERVICES:
            (self.home / f'{s}.jsonl').write_text('')
        start = time.monotonic()
        transitions = []
        if actions is not None:
            previous = reset_sha
            for s in actions:
                req = Request(
                    f'http://127.0.0.1:{self.ports[s]}/fixture-transition',
                    method='POST',
                    headers={'x-atlas-trial': cfg['trial']},
                    data=b'',
                )
                with OPENER.open(req, timeout=2) as res:
                    item = json.loads(res.read(2048))
                    if res.code != 200 or item['before_sha256'] != previous:
                        raise RuntimeError('state transition continuity failure')
                transitions.append(item)
                previous = item['after_sha256']
        outcomes = []
        for route in ROUTES:
            req = Request(
                f'http://127.0.0.1:{self.ports[route[0]]}/fixture',
                headers={'x-atlas-trial': cfg['trial']},
            )
            try:
                try:
                    res = OPENER.open(req, timeout=4)
                except HTTPError as exc:
                    res = exc
                with res:
                    body = json.loads(res.read(4096))
                    code = res.code
                outcomes.append({'route': route[0], 'status': code, 'visited': body['visited']})
            except (OSError, ValueError, KeyError, TimeoutError):
                outcomes.append({'route': route[0], 'status': 0, 'visited': []})
        all_spans = []
        for s in SERVICES:
            for line in (self.home / f'{s}.jsonl').read_text().splitlines():
                all_spans.append(json.loads(line))
        spans = [z for z in all_spans if z['service'] not in mask]
        return {
            'trial': cfg['trial'],
            'outcomes': outcomes,
            'spans': spans,
            'emitted_count': len(all_spans),
            'elapsed_ms': round((time.monotonic() - start) * 1000, 3),
            'reset_sha256': reset_sha,
            'reset_verified': True,
            'transitions': transitions,
            'final_state_sha256': self.digest(json.loads((self.home / 'state.json').read_text())),
        }

    def runner(self, faults=(), mask=(), flaky=None):
        if (
            not set(faults) <= set(SERVICES)
            or not set(mask) <= set(SERVICES)
            or (flaky and flaky not in SERVICES)
        ):
            raise ValueError('only local fixture services permitted')
        hidden_faults = tuple(faults)
        masked = frozenset(mask)

        def run(repairs, repeat):
            if not set(repairs) <= set(SERVICES):
                raise ValueError('invalid local substitute registry')
            cfg = {
                'ports': self.ports,
                'trial': uuid.uuid4().hex,
                'faults': hidden_faults,
                'repairs': list(repairs),
                'repeat': repeat,
                'flaky': flaky,
                'mode': 'stateless',
            }
            return self._execute(cfg, masked)

        return run

    def alternative_runner(self):
        # Service-owned alternative recovery routes: A alone or B and C together.
        registry = ('s02', 's04', 's14')

        def run(actions, repeat):
            if len(set(actions)) != len(actions) or not set(actions) <= set(registry):
                raise ValueError('invalid alternative fixture actions')
            cfg = {
                'ports': self.ports,
                'trial': uuid.uuid4().hex,
                'faults': (),
                'repairs': list(actions),
                'repeat': repeat,
                'flaky': None,
                'mode': 'alternative',
            }
            return self._execute(cfg)

        return run

    def stateful_runner(self):
        registry = ('s02', 's04', 's07', 's14')

        def run(actions, repeat):
            if (
                len(actions) > 4
                or len(set(actions)) != len(actions)
                or not set(actions) <= set(registry)
            ):
                raise ValueError('only unique ordered local fixture transitions permitted')
            cfg = {
                'ports': self.ports,
                'trial': uuid.uuid4().hex,
                'faults': (),
                'repairs': [],
                'repeat': repeat,
                'flaky': None,
                'mode': 'stateful',
            }
            return self._execute(cfg, actions=actions)

        return run
