# Local remediation commands
Baseline exact source e73143013d6eb0287e90fcc78085e26c88e115ce.
Python 3.12, dependency file requirements.txt, Node installed on supplied cloud computer.
No network targets, external probes, deployment or remote writes.

- python -m venv /tmp/atlas-v4 && /tmp/atlas-v4/bin/pip install -r requirements.txt
- /tmp/atlas-v4/bin/python -m unittest discover -s tests -p test_diagnosis.py -v (baseline 10/10 and final 10/10)
- node --test tests/test-edge.mjs (baseline and final 3/3)
- /tmp/atlas-v4/bin/python -m unittest discover -s tests -p test_minimality.py -v (2/2)
- /tmp/atlas-v4/bin/python minimality_reference.py > evidence/remediation/minimality-reference.json
- PG_BIN_DIR=/tmp/manaz-pg-apt/root/usr/lib/postgresql/17/bin PG_SHARE_DIR=/tmp/manaz-pg-apt/root/usr/share/postgresql/17 PATH=/tmp/atlas-v4/bin:$PATH bash tests/run-postgres.sh (PG17.12; 8 persisted cases plus isolation)
- Python invocation imports Cluster, investigate, investigate_ordered, formal_eval.evaluate, evaluate_all and CASES: for each case run a separate fixture with the declared max=180 or 3 for budget; assert execution sum of trial rows, then run evaluate(c). Persist to fresh-process.json, preserving historical observed.json.
- node --test architecture/public-staging-v3/tests/atlas-copy.test.mjs from repo root (1/1 DOM double, not browser)
- Original ordered.py from git show HEAD, imported as a separate module against same disposable masked runner: red-ordered-ledger.log reports counted 1 and recorded 0. New test expects 3/3 and REVIEW. No old historical data modified.
- Broad unittest discovery includes test_postgres.py requiring ATLAS_TEST_DSN: discovery-red.log records expected missing local prerequisite, not a product failure. Correctly run SQL separately with isolated database.
