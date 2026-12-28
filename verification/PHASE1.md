# Phase 1 formatting verification

Baseline `fe37dbcf2f731930096272174c0809b664fb872b`; local candidate only.
No production, database, external-service, benchmark-value or test-expectation
changes. Existing JSON, CSV and dataset files are byte-identical to baseline.
Older `verification/clean-run.txt`, `verification/browser-clean.txt`,
`verification/benchmark-clean.txt` and `verification/RESULTS.md` describe the
prior baseline run, not the refactor. Prior recorded manifests that incorporate
source-file hashes must be reproduced at the exact original revision, not
relabelled with the new source hash.

## Formatting audit

- Pinned Black 25.11.0, Python 3.12, line length 110, safe mode; its pinned
  string-processing option split long literals, and exact-value adjacent strings
  wrapped remaining SQL/regex. Prettier 3.6.2 print width 110, plus explicit
  exact-value wrapping of long string/template literals. No fixtures or data
  artifacts reformatted.
- 92 executable files. All authored executable JS, MJS, Python included. Files
  with TypeScript extension: none. Character lengths measured by source line.

| Extension | Files | Lines >120 before → after | Max before → after |
| --- | ---: | ---: | ---: |
| .py | 71 | 679 → 0 | 932 → 119 |
| .mjs | 13 | 159 → 0 | 621 → 118 |
| .js | 8 | 76 → 0 | 1322 → 117 |
| **Total** | **92** | **914 → 0** | **1322 → 119** |

All 71 Python abstract syntax trees exactly equal to baseline (excluding source
locations). All 21 JavaScript/MJS normalized Babel syntax trees equal (source
locations, formatting metadata, equivalent exact literal concatenations and
one standalone empty semicolon ignored). The literal check retains exact
cooked text and dynamic interpolation expressions. All tests were formatted
without changing their assertions or expected values. `git diff --check` clean.

## Fresh candidate local test run

- `python reproduce.py`: PASS: 177 Python unit tests, 4 Node tests, both PGlite
  suites, 10 guest HTTP semantic product workflows, origin/traversal/host
  rejection boundaries.
- Independent local gateway run of `products-host-stage/tests/v2.py`: PASS,
  including multi-fault repair, partial capture, unknown fixture denial, static
  recorded evidence and arbitrary action/script route denial.
- All execution local, guest synthetic inputs only; no authenticated customer
  deployment, production SLA or measured global service guarantee.

- Headless Chromium guest workflow suite: all ten product browser workflows
  passed using the available compatible binary. See the raw log.
