"""Owned simulated adapters, real SQLite/Python execution; truth remains in fixture evaluator."""

from workload import Workload
from atlas import digest

SERVICES = ('identity', 'ledger-db', 'catalog', 'pricing', 'inventory', 'dispatch')
FAULT = {
    'identity': 'auth_scope',
    'ledger-db': 'db_schema',
    'catalog': 'catalog_parse',
    'pricing': 'pricing_zero',
    'inventory': 'stock_missing',
    'dispatch': 'delivery_ack',
}


class MultiWorkload(Workload):
    def __init__(self, configured, substitutions):
        super().__init__()
        self.configured = frozenset(configured)
        self.substitutions = frozenset(substitutions)

    def mode(self, s):
        return FAULT[s] if s in self.configured and s not in self.substitutions else 'healthy'

    def auth(self, _):
        return super().auth(self.mode('identity'))

    def invoice(self, _):
        return super().invoice(self.mode('ledger-db'))

    def stock(self, _):
        return super().stock(self.mode('inventory'))

    def delivery(self, _):
        return super().delivery(self.mode('dispatch'))

    def pricing(self, _):
        def price():
            def catalog():
                return int('invalid' if self.mode('catalog') != 'healthy' else '250')

            value = self.call('catalog', 'parse_price', catalog)
            if self.mode('pricing') != 'healthy':
                return value // 0
            return value * 2

        return self.call('pricing', 'calculate', price)


def capture(routes, configured, substitutions=(), mask=()):
    assert set(configured) <= set(SERVICES) and set(substitutions) <= set(SERVICES)
    w = MultiWorkload(configured, substitutions)
    try:
        for i, r in enumerate(routes):
            w.request(r, 'opaque', i)
        allspans = sorted(w.spans, key=lambda z: z['start_tick'])
        visible = [s for s in allspans if s['service'] not in mask]
        # collector-side expected count and digest from actually emitted spans, NOT fault labels.
        return {
            'spans': visible,
            'manifest': {
                'emitted_count': len(allspans),
                'digest': digest(allspans),
                'requests': len(routes),
            },
        }
    finally:
        w.close()


def fixture(routes, configured, mask=()):
    # Analyzer gets callable only. Each intervention swaps one whole owned fixture adapter
    # to a known-good implementation; no access to hidden configured defects.
    def run(substitutions):
        return capture(routes, configured, substitutions, mask)

    return run
