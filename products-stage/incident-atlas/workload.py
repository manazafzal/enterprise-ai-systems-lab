"""Actual in-process sandbox workload. Logical ticks are deterministic, not wall timing."""

import sqlite3, hashlib
from contextlib import contextmanager


class DependencyFailure(Exception):
    pass


class Workload:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript(
            "CREATE TABLE invoices(id INTEGER PRIMARY KEY, cents INTEGER CHECK(cents>=0)); INSERT INTO invoices VALUES(1,12000); CREATE TABLE stock(id INTEGER PRIMARY KEY,qty INTEGER); INSERT INTO stock VALUES(1,5);"
        )
        self.spans = []
        self.stack = []
        self.seq = 0
        self.tick = 0

    @contextmanager
    def span(self, service, operation):
        self.seq += 1
        s = {
            "trace_id": self.trace,
            "span_id": f"{self.seq:016x}",
            "parent_id": self.stack[-1]["span_id"] if self.stack else None,
            "service": service,
            "operation": operation,
            "start_tick": self.tick,
            "end_tick": None,
            "status": "OK",
            "error_kind": None,
        }
        self.tick += 1
        self.stack.append(s)
        try:
            yield s
        except DependencyFailure:
            s["status"] = "ERROR"
            s["error_kind"] = "dependency"
            raise
        except Exception as e:
            s["status"] = "ERROR"
            s["error_kind"] = type(e).__name__
            raise DependencyFailure() from e
        finally:
            self.tick += 1
            s["end_tick"] = self.tick
            self.stack.pop()
            self.spans.append(s)

    def call(self, service, op, fn):
        with self.span(service, op):
            return fn()

    def invoice(self, mode):
        def sql():
            if mode == 'db_schema':
                return self.db.execute("SELECT absent FROM invoices").fetchone()[0]
            return self.db.execute("SELECT cents FROM invoices WHERE id=1").fetchone()[0]

        return self.call("ledger-db", "lookup_invoice", sql)

    def auth(self, mode):
        def verify():
            token = {"scope": "read"} if mode == 'auth_scope' else {"scope": "request"}
            if token["scope"] != "request":
                raise PermissionError("fixture scope mismatch")
            return True

        return self.call("identity", "verify_scope", verify)

    def pricing(self, mode):
        def price():
            def catalog():
                record = {"price": "not-integer"} if mode == 'catalog_parse' else {"price": 250}
                return int(record["price"])

            value = self.call("catalog", "parse_price", catalog)
            if mode == 'pricing_zero':
                return value // 0
            return value * 2

        return self.call("pricing", "calculate", price)

    def stock(self, mode):
        def reserve():
            if mode == 'stock_missing':
                return self.db.execute("SELECT qty FROM stock WHERE id=99").fetchone()[0]
            return self.db.execute("SELECT qty FROM stock WHERE id=1").fetchone()[0]

        return self.call("inventory", "lookup_stock", reserve)

    def delivery(self, mode):
        def send():
            payload = {"ack": False} if mode == 'delivery_ack' else {"ack": True}
            if not payload["ack"]:
                raise TimeoutError("fixture downstream response lacked acknowledgement")
            return payload

        return self.call("dispatch", "confirm_ack", send)

    def request(self, route, mode, trace_no):
        self.trace = hashlib.sha256(f"{trace_no}".encode()).hexdigest()[:32]

        def pipeline():
            self.auth(mode)
            if route == 'invoice':
                self.call("billing", "prepare_invoice", lambda: self.invoice(mode))
            else:
                self.call(
                    "orders", "quote_and_reserve", lambda: (self.pricing(mode), self.stock(mode))
                )
                self.delivery(mode)

        try:
            return self.call("gateway", route, pipeline)
        except DependencyFailure:
            return None

    def close(self):
        self.db.close()


def execute(routes, mode, *, epoch=0, mask=None):
    w = Workload()
    w.tick = epoch
    for i, route in enumerate(routes):
        w.request(route, mode[i] if isinstance(mode, list) else mode, epoch + i)
    w.close()
    spans = sorted(w.spans, key=lambda x: (x["start_tick"], x["span_id"]))
    if mask:
        # Controlled missing telemetry, not hidden by analyzer.
        spans = [x for x in spans if x["service"] not in mask]
    return spans
