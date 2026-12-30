# DataChronos — verified test results

**1,200/1,200 scenario checks passed** on the corrected local research implementation.

1,200 scenarios on PostgreSQL 16 and 17; 440 accepted corrections, 40 deduplicated retries, and 720 expected rejections.

## Evidence and reproduction

- [Case index and SHA-256 digests](cases-index.json): family counts, record shards and integrity hashes.
- [Campaign runner / methodology](../../../products-stage/datachronos/v3/README.md)
- [PostgreSQL 16 reproduction](postgres16-summary.json)
- [All six systems: methodology, results and limitations](../README.md)
- [Checksum manifest](../SHA256SUMS)

```sh
bash products-stage/datachronos/v3/test-scenario-campaign.sh --output /tmp/chronos-cases.jsonl
```

See the linked methodology for dependencies, complete reproduction commands, independent expected outcomes, and known limits.

Each compressed JSONL shard contains recorded inputs or reproducible input identity, expected/actual outcomes, and test disposition. A correct HOLD, BLOCK or rejection is a successful test of the guardrail, not approval. 

## Recorded case files

- [cases-01.jsonl.gz](cases-01.jsonl.gz) — 300 case records
- [cases-02.jsonl.gz](cases-02.jsonl.gz) — 300 case records
- [cases-03.jsonl.gz](cases-03.jsonl.gz) — 300 case records
- [cases-04.jsonl.gz](cases-04.jsonl.gz) — 300 case records

## Source and scope

543 public UK Department for Transport spending rows establish the baseline; correction workflows are simulated. Automated operator-style scenarios using public data where appropriate; no independent human participants, customer deployment, or production certification claimed. These results describe this source release, not the currently hosted demonstration backend.
