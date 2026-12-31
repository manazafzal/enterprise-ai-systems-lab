# Runtime dependency assurance (31 December 2026)

The retained five guest products no longer use Pillow. Removed that obsolete direct dependency
rather than attempting an unverified upgrade. The Atlas v3 local telemetry API/SDK pair is pinned
together to OpenTelemetry 1.46.2; its resolved semantic-conventions and typing-extension versions,
and the actual psycopg binary version, are also explicitly pinned for the tested Python 3.12
environment. Historical study results are unchanged.

A clean Python 3.12 virtual environment with all eleven runtime distributions (and no Pillow)
passed `pip check`, the complete `python reproduce.py` core suite including the five local HTTP
guest fixtures and Incident Atlas V2, and ten actual-process Atlas v3 diagnostic tests. The Python
advisory check on the resulting eleven exact runtime versions reported zero known findings at
check time. The prior direct requirements audit reported three known findings in two package
versions. This does not establish a fully hash-locked system-package supply chain or prove absence
of future vulnerabilities.

Reproduce on an isolated Linux Python 3.12 environment:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r products-host-stage/requirements.txt
python -m pip install -r products-stage/incident-atlas/v3/requirements.txt
python -m pip check
python reproduce.py
(cd products-stage/incident-atlas/v3 && python -m unittest discover -s tests -p test_diagnosis.py -v)
```

All checks use local bounded public or synthetic fixtures; no production data or hosted changes
were made. See [rights and reuse](RIGHTS.md) for the separate owner reuse decision.
