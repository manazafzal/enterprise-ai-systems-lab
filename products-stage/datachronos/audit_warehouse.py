"""On-demand independent verification of durable synthetic DataChronos warehouse snapshots.
Run from a real scheduler only for active workflows; this is not an account keepalive.
"""

import argparse, json, sys
from engine import Warehouse


def main():
    p = argparse.ArgumentParser()
    p.add_argument('path')
    p.add_argument('--all-pending', action='store_true')
    args = p.parse_args()
    from pathlib import Path

    if not Path(args.path).is_file():
        p.error('existing file required')
    w = Warehouse(args.path)
    try:
        targets = (
            [
                r[0]
                for r in w.db.execute(
                    "SELECT version FROM receipt r WHERE valid=0 AND NOT EXISTS(SELECT 1 FROM rebuild_audit a WHERE a.version=r.version AND a.result='PASS') ORDER BY version"
                )
            ]
            if args.all_pending
            else []
        )
        if w.version not in targets:
            targets.append(w.version)
        results = [w.audit(v) for v in targets]
        print(json.dumps(results, indent=2))
        return 0 if all(x['result'] == 'PASS' for x in results) else 2
    finally:
        w.close()


if __name__ == '__main__':
    sys.exit(main())
