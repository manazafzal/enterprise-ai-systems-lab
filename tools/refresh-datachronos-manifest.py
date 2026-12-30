#!/usr/bin/env python3
"""Review-only repair of the intentionally upgraded engine entry, not a blanket rehash."""
import argparse
import hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / 'SHA256SUMS'
ENGINE = './products-stage/datachronos/engine.py'
ORIGINAL = ROOT / 'products-stage/datachronos/upgrade-evidence/engine.original.py'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='refresh only the engine entry')
    args = parser.parse_args()
    lines = MANIFEST.read_text().splitlines(keepends=True)
    mismatches = []
    replacement = None
    for i, line in enumerate(lines):
        expected, file = line.rstrip('\n').split('  ', 1)
        path = (ROOT / file).resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError('manifest path outside repository')
        actual = digest(path)
        if expected != actual:
            mismatches.append(file)
            if file == ENGINE:
                if expected != digest(ORIGINAL):
                    raise ValueError('engine mismatch is not the original archived revision')
                replacement = (i, f'{actual}  {file}\n')
    print('Mismatches:', mismatches)
    if not mismatches:
        return 0
    if mismatches != [ENGINE] or replacement is None:
        print('Unexpected drift; no files changed')
        return 2
    if not args.write:
        print('Known engine upgrade; explicit --write required')
        return 1
    i, line = replacement
    lines[i] = line
    MANIFEST.write_text(''.join(lines))
    print('Updated exactly the engine entry')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
