from sandbox import fixture
from experiment import investigate

# Curated static scenario registry. No caller-defined adapter/trace or arbitrary code.
CASES = {
    "chain-masked-failure": (["order", "invoice"], ("identity", "catalog", "dispatch"), ()),
    "multi-route": (["order", "invoice"], ("ledger-db", "inventory"), ()),
    "missing-success-span": (["order", "invoice"], ("inventory",), ("catalog",)),
    "healthy-partial": (["order"], (), ("dispatch",)),
    "healthy-complete": (["order", "invoice"], (), ()),
}


def execute_case(case):
    if case not in CASES:
        raise ValueError("approved fixture only")
    routes, configured, mask = CASES[case]
    r = investigate(fixture(routes, configured, mask))
    return {
        "case": case,
        "scope": (
            "Actual bounded owned fixture substitutions; no production changes, no passive causal proof."
            " Original leaf baseline observes fewer runs."
        ),
        **r,
    }
