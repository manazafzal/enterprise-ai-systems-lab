# Three self-contained browser studies

When the optional guest host is unavailable, the portfolio can still run the supported examples in a browser. The pages identify local execution. No packages, remote calls, account, uploads or external changes are required. The input module contains only fictional records. Neither the browser nor the examples are an access-control mechanism.

| Study | Browser calculation | Checked against Python |
|---|---|---|
| [ContractOps](https://manazafzal.com.au/apps/contractops/?mode=browser) | Follow signed amendments by effective and knowledge dates, preserve unchanged fields, and calculate the notice date | 832 comparisons of status, date and owner over 13 contracts |
| [RevenueReconcile](https://manazafzal.com.au/apps/revenue-reconcile/?mode=browser) | Allocate quantities across receipts with credit, price, scope, capacity and reference checks. Hold a second solution or an exhausted search | 19 comparisons of disposition, reason and allocation |
| [Dispute Trace](https://manazafzal.com.au/apps/dispute-trace/?mode=browser) | Compare the last material answer, confirmed handoffs, customer evidence and a selectable observation window | 126 comparisons of state and review outcome across 21 histories |

## Reproduce from the repository root

```sh
cd architecture/portable-studies
python3 -B export.py
git diff --exit-code -- inputs.mjs oracle.json
node --test compare.test.mjs
```

The generator uses the three existing Python programs. It checks the demo document inventory and excludes contracts containing non-procurement records and all other tenants. The revenue program parses synthetic invoices before export. One unbalanced source is excluded because it cannot enter the allocation step. The dispute program exports validated fixture histories. The browser reads the inputs alone. The separate reference file is used only by the tests.

These are 977 comparisons on reused examples and two parameter and budget tests. They are separate from the six-project scenario campaign. They do not establish parity for arbitrary documents, identity management, authenticated tenant isolation, durable writes or real-world decisions. No legal, payment or customer action is authorised.
