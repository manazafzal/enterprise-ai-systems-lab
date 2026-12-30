# Retained guest gateway

Local bounded demonstration gateway for the five retained systems only. No remote server, external customer data, paid service or production database is required. Current allowed slugs: contractops, datachronos, dispute-trace, incident-atlas, revenue-reconcile. Removed standalone slugs and paths are rejected.

## Run locally
From repository root:
```sh
python -m pip install -r products-host-stage/requirements.txt
PORT=8080 RSS_CAP_MIB=400 python products-host-stage/gateway.py
# separate terminal
python products-host-stage/tests/e2e.py http://127.0.0.1:8080
# use a fresh gateway process for V2 and browser suites
python products-host-stage/tests/v2.py http://127.0.0.1:8080
CHROMIUM_PATH=/path/to/chromium python products-host-stage/tests/browser.py http://127.0.0.1:8080
CHROMIUM_PATH=/path/to/chromium python products-host-stage/tests/v2_browser.py http://127.0.0.1:8080
```

Dockerfile: `docker build -t products-guest -f products-host-stage/Dockerfile .`. Docker deployment and provider limits require separate verification. The local watchdog, anonymous fixture scope, path allowlist, body/response capping, and serialized compute lease are retained. DataChronos is limited to generated 10,000-event runs in this guest; its v3 ledger and native PostgreSQL verification are separate local research. ContractOps fixture source integrity and RevenueReconcile credit/quantity rules remain unchanged. No arbitrary trace or actual invoice uploads are supported.

The historical ten-study logs under `evidence/` describe the older release only; original source and retired fixture evidence remain available in prior Git versions. This gateway's current tests exercise five retained workflows and assert removed routes are rejected. The guest server is neither managed IAM nor evidence of live authenticated production use.
