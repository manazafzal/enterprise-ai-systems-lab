> Historical verification record of the previous ten-study release; references below are from that immutable Git version, not the current catalog. For the current retained implementation see [README.md](README.md).

# Incident Atlas + LabScope V2 local portable candidate
Exact base archive ten-products-portable.zip verified SHA-256 312361f5abc94a7439cffd9a8907cbb61bb391b1f6d3b16953c69dadb9b40a11 before extraction to new separate folder. No previous package, host, live domain, credentials or production route changed.

Changed:
- products-stage/incident-atlas/{sandbox.py,experiment.py,multi_cases.py,server.py,web/index.html}: five approved synthetic multi-fault scenarios, actual Python/SQLite known-good substitute search, collector digest/count, minimal sets and trials, explicit REVIEW for missing successful spans and healthy partial capture. No arbitrary user trace or adapter on new endpoint, no external effects. Existing /api/analyze and /api/reproduce continue. Strong leaf comparator observes one run vs intervention access; not passive RCA superiority.
- products-stage/labscope/recorded/{llm-v1.json,uci-v1.json,provenance-v1.json,pins.json,repro/...}, static UI: read-only actual prior CPU LLM and UCI fitting results, 16 raw LLM rows and 3 model comparisons. Full raw evidence downloadable. Pinned hashes checked by gateway before serving, protects accidental mutation not privileged replacement/authenticity. No live inference or model weights. Reproduction scripts retained in local folder only, never public routes. UCI source attribution in repro/uci README/data. Existing semantic benchmark remains live bounded local run.
- products-host-stage/gateway.py: GET exact artifact routes only; fixed filenames/digest validation, no arbitrary filesystem path. Incident POST exact five case IDs only, retains shared serialized child, 60 requests/min global compute, 35s request timeout, 2MB input/4MB output, session locks/lease, 400MiB configured cap. Recorded static evidence does not launch compute child, as existing static artifact routes. No authentication claim for guest mode. 
- products-host-stage/tests/{v2.py,v2_browser.py}: new API + browser regressions.

Actual local tests with RSS_CAP_MIB=400 and native SQLite AgentProof guest mode:
1. Original ten product API E2E incl existing semantics and datachronos session isolation, origin/host/traversal denials: PASS. Peak gateway+child RSS 176,624 KiB (~172.5 MiB); VisionForge highest, new incident isolated peak 39,380 KiB. Sampled RSS 50ms, not production guarantee; no LLM runtime in gateway.
2. Original ten Chromium browser flows PASS; no HTTP errors, Revenue busy/retry recovery PASS.
3. V2 fixture repair and controls, two missing captures REVIEW, healthy complete status, unknown/custom POST denied, read-only evidence and arbitrary repro script path denied; PASS. V2 Chromium actual repair and partial-capture REVIEW, both evidence sets, no page errors, mobile no overflow. Fixed initial UI 429 race by disabling repair until baseline catalog loads.
4. Logs/screenshots in evidence-v2. Raw model inference is prior measured record, not re-executed in guest. Additional local reproduction instructions in recorded/repro.

Run from products-host-stage: PORT=18848 RSS_CAP_MIB=400 python gateway.py. In separate terminal python tests/e2e.py http://127.0.0.1:18848; python tests/v2.py same base; browser tests start fresh gateway to avoid leases. No publication. This is candidate ready for independent review, not actual deployment, production security or external buyer validation.
