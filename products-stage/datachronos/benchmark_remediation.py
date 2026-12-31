"""Bounded synthetic SQLite comparison: identical workload across three modes."""

import json
from pathlib import Path
import random
import statistics
import tempfile
import time
from engine import Warehouse

N = 10000
SEED = 812
REPEATS = 3
MODES = (
    ('incremental_full', 'incremental', 'full'),
    ('full_rebuild', 'full', 'full'),
    ('incremental_affected', 'incremental', 'affected'),
)


def footprint(w, path):
    size = lambda p: p.stat().st_size if p.exists() else 0
    return {
        'pages': w.db.execute('PRAGMA page_count').fetchone()[0],
        'page_size': w.db.execute('PRAGMA page_size').fetchone()[0],
        'freelist': w.db.execute('PRAGMA freelist_count').fetchone()[0],
        'db_bytes': size(path),
        'wal_bytes': size(Path(str(path) + '-wal')),
    }


def workload(count, offset):
    return [
        dict(op='insert', id=N + offset + i, account=i % 120, day=i % 90, amount_cents=110 + i)
        for i in range(count)
    ]


def run(mode, strategy, verification, batch_size, depth):
    with tempfile.TemporaryDirectory(prefix='chronos-bench-') as tmp:
        path = Path(tmp) / 'ledger.sqlite'
        w = Warehouse(str(path), n=N, seed=SEED)
        try:
            for step in range(depth):
                w.apply(workload(5, step * 100), verify_mode='affected')
            before = footprint(w, path)
            start = time.perf_counter()
            r = w.apply(workload(batch_size, 1000), strategy=strategy, verify_mode=verification)
            elapsed = (time.perf_counter() - start) * 1000
            stopped = footprint(w, path)
            start = time.perf_counter()
            audit = w.audit()
            audit_ms = (time.perf_counter() - start) * 1000
            assert audit['result'] == 'PASS'
            return {
                'mode': mode,
                'elapsed_ms': round(elapsed, 3),
                'audit_ms': round(audit_ms, 3),
                'candidate': r['candidate'],
                'profile': r['profile'],
                'version': r['version'],
                'commit_status': r['verification_status'],
                'before': before,
                'after': stopped,
                'source_hash': audit['source_sha256'],
                'feature_hash': audit['feature_sha256'],
            }
        finally:
            w.close()


def main():
    rows = []
    for batch_size in (1, 100):
        for depth in (0, 5):
            results = []
            for repeat in range(REPEATS):
                order = list(MODES)
                random.Random(SEED + repeat).shuffle(order)
                results.extend(run(*mode, batch_size, depth) for mode in order)
            assert len({r['source_hash'] for r in results}) == 1
            assert len({r['feature_hash'] for r in results}) == 1
            summaries = {}
            for mode, _, _ in MODES:
                group = [r for r in results if r['mode'] == mode]
                summaries[mode] = {
                    'median_ms': statistics.median(r['elapsed_ms'] for r in group),
                    'raw_ms': [r['elapsed_ms'] for r in group],
                    'audit_raw_ms': [r['audit_ms'] for r in group],
                    'lock_wait_raw_ms': [r['profile']['lock_wait_ms'] for r in group],
                    'row_counts': [r['candidate']['event_rows_returned'] for r in group],
                    'storage_growth_pages': [
                        r['after']['pages'] - r['before']['pages'] for r in group
                    ],
                }
            rows.append(
                {
                    'batch_size': batch_size,
                    'prior_history_depth': depth,
                    'summaries': summaries,
                    'observations': results,
                }
            )
    print(
        json.dumps(
            {
                'n_initial_synthetic_events': N,
                'seed': SEED,
                'repeats': REPEATS,
                'independent_full_audit_all_modes': 'PASS',
                'workloads': rows,
                'limitations': 'Single writer; lock wait measured without induced contention here; separate race test. '
                'Small sample reports raw distribution, no p95 claim. Rows returned not physical reads. '
                'WAL/db file sizes and logical pages include history/index writes. Full audit still scans history. '
                'Affected mode does not immediately verify untouched accounts. No production performance claim.',
            },
            indent=2,
        )
    )


if __name__ == '__main__':
    main()
