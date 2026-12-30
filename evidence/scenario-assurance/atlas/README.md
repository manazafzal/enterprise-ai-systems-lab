# Incident Atlas — verified test results

**1,264/1,264 scenario checks passed** on the corrected local research implementation.

1,264 scenarios, including 100 instrumented local HTTP/OpenTelemetry runs across 20 service processes.

## Evidence and reproduction

- [Case index and SHA-256 digests](cases-index.json): family counts, record shards and integrity hashes.
- [Campaign runner / methodology](../../../products-stage/incident-atlas/v3/evidence/scenario-campaign/README.md)
- [Detailed protocol and source provenance](../../../products-stage/incident-atlas/v3/evidence/scenario-campaign/README.md)
- [All six systems: methodology, results and limitations](../README.md)
- [Checksum manifest](../SHA256SUMS)

```sh
cd products-stage/incident-atlas/v3 && python tests/scenario_campaign.py --output /tmp/atlas-cases.jsonl
```

See the linked methodology for dependencies, complete reproduction commands, independent expected outcomes, and known limits.

Each compressed JSONL shard contains recorded inputs or reproducible input identity, expected/actual outcomes, and test disposition. A correct HOLD, BLOCK or rejection is a successful test of the guardrail, not approval. 

## Recorded case files

- [cases-01.jsonl.gz](cases-01.jsonl.gz) — 300 case records
- [cases-02.jsonl.gz](cases-02.jsonl.gz) — 300 case records
- [cases-03.jsonl.gz](cases-03.jsonl.gz) — 300 case records
- [cases-04.jsonl.gz](cases-04.jsonl.gz) — 300 case records
- [cases-05.jsonl.gz](cases-05.jsonl.gz) — 64 case records

## Source and scope

64 as-of reconstructions use factual public notices from two provider incidents; remaining fault workflows are fictional or local fixtures. Automated operator-style scenarios using public data where appropriate; no independent human participants, customer deployment, or production certification claimed. These results describe this source release, not the currently hosted demonstration backend.
