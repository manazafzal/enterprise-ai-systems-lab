"""Offline local fixture/oracle replay, not signer or historical timing authentication."""

import sys
from pathlib import Path
import core

if len(sys.argv) != 2:
    raise SystemExit("usage: python verify_manifest.py <manifest.json>")
p = Path(sys.argv[1])
try:
    if p.stat().st_size > core.MAX_MANIFEST_BYTES:
        raise ValueError("manifest size")
    e = core.strict_load(p.read_bytes())
    core.verify(e)
    if p.stem != e["sha256"]:
        raise ValueError("filename mismatch")
except (ValueError, KeyError, TypeError, OSError, RecursionError) as exc:
    raise SystemExit("FAIL " + str(exc))
print("PASS local fixture/oracle replay and SHA-256", e["sha256"], "; timing/provenance not authenticated")
