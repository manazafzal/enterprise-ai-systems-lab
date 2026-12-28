"""Local synthetic snapshot & feature lineage oracle. No network, no uploaded SQL."""

import sqlite3, random, hashlib, json, time, tracemalloc, statistics
from collections import defaultdict
from pathlib import Path

MAX_EVENTS = 1_000_000
MAX_CHANGES = 500
DAYS = 90
ACCOUNTS = 120
DAG = {
    "event_revision": [],
    "daily": ["event_revision"],
    "trailing7_count": ["daily"],
    "trailing30_amount": ["daily"],
}
SCHEMA = (
    "\n"
    "PRAGMA foreign_keys=ON;\n"
    "CREATE TABLE snapshot(version INTEGER PRIMARY KEY,parent INTEGER REFERENCES "
    "snapshot(version),schema_version INTEGER NOT NULL,change_kind TEXT NOT NULL,created_at "
    "TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);\n"
    "CREATE TABLE event_revision(event_id INTEGER NOT NULL,account INTEGER NOT NULL "
    "CHECK(account>=0),day INTEGER NOT NULL CHECK(day>=0 AND day<90),amount_cents INTEGER "
    "NOT NULL CHECK(amount_cents>=0),valid_from INTEGER NOT NULL REFERENCES "
    "snapshot(version),valid_to INTEGER REFERENCES snapshot(version),PRIMARY KEY(event_id,"
    "valid_from),CHECK(valid_to IS NULL OR valid_to>valid_from));\n"
    "CREATE UNIQUE INDEX one_current_event ON event_revision(event_id) WHERE valid_to IS "
    "NULL;\n"
    "CREATE INDEX event_account_day_version ON event_revision(account,day,valid_from,"
    "valid_to);\n"
    "CREATE TABLE account(id INTEGER PRIMARY KEY);\n"
    "CREATE TABLE day_spine(day INTEGER PRIMARY KEY);\n"
    "CREATE TABLE feature_revision(account INTEGER NOT NULL,day INTEGER NOT NULL,daily_count "
    "INTEGER NOT NULL,daily_amount INTEGER NOT NULL,count7 INTEGER NOT NULL,amount30 INTEGER "
    "NOT NULL,valid_from INTEGER NOT NULL REFERENCES snapshot(version),valid_to INTEGER "
    "REFERENCES snapshot(version),PRIMARY KEY(account,day,valid_from),CHECK(valid_to IS NULL "
    "OR valid_to>valid_from));\n"
    "CREATE UNIQUE INDEX one_current_feature ON feature_revision(account,day) WHERE valid_to "
    "IS NULL;\n"
    "CREATE INDEX features_by_account_day ON feature_revision(account,day,valid_from,"
    "valid_to);\n"
    "CREATE TABLE changed_key(version INTEGER NOT NULL REFERENCES snapshot(version),event_id "
    "INTEGER NOT NULL,old_account INTEGER,old_day INTEGER,new_account INTEGER,new_day "
    "INTEGER,op TEXT NOT NULL,PRIMARY KEY(version,event_id));\n"
    "CREATE TABLE receipt(version INTEGER PRIMARY KEY REFERENCES snapshot(version),"
    "source_sha TEXT NOT NULL,feature_sha TEXT NOT NULL,oracle_sha TEXT NOT NULL,valid "
    "INTEGER NOT NULL CHECK(valid IN (0,1)));\n"
    "CREATE TABLE approval_manifest(version INTEGER PRIMARY KEY REFERENCES snapshot(version),"
    "plan_sha TEXT NOT NULL,approval_kind TEXT NOT NULL,manifest_json TEXT NOT NULL);\n"
)
FULL_SQL = """
WITH daily AS (
 SELECT account,day,COUNT(*) AS cnt,SUM(amount_cents) AS amt FROM event_revision
 WHERE valid_from<=? AND (valid_to IS NULL OR valid_to>?) GROUP BY account,day
), dense AS (
 SELECT a.id AS account,d.day,COALESCE(x.cnt,0) AS cnt,COALESCE(x.amt,0) AS amt
 FROM account a CROSS JOIN day_spine d LEFT JOIN daily x ON x.account=a.id AND x.day=d.day
)
SELECT account,day,cnt,amt,
 SUM(cnt) OVER(PARTITION BY account ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW),
 SUM(amt) OVER(PARTITION BY account ORDER BY day ROWS BETWEEN 29 PRECEDING AND CURRENT ROW)
FROM dense ORDER BY account,day
"""


def sha(rows):
    h = hashlib.sha256()
    for row in rows:
        h.update(json.dumps(list(row), separators=(",", ":")).encode() + b"\n")
    return h.hexdigest()


def measure(fn):
    tracemalloc.start()
    start = time.perf_counter()
    try:
        value = fn()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return value, {"wall_ms": round((time.perf_counter() - start) * 1000, 3), "python_peak_bytes": peak}


def valid_int(x, lo, hi):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError("typed field out of bounds")
    return x


def normalize(change, schema):
    if not isinstance(change, dict) or set(change) - {
        "op",
        "id",
        "account",
        "day",
        "amount_cents",
        "value_minor",
        "note",
    }:
        raise ValueError("unknown field")
    op = change.get("op")
    eid = valid_int(change.get("id"), 0, 2_000_000_000)
    if op == "delete":
        if set(change) != {"op", "id"}:
            raise ValueError("delete accepts only id")
        return op, eid, None
    if op not in ("insert", "update"):
        raise ValueError("unrecognized operation")
    col = "amount_cents" if schema == 1 else "value_minor"
    expected = {"op", "id", "account", "day", col}
    if not (expected <= set(change) <= expected | ({"note"} if schema == 2 else set())):
        raise ValueError("schema drift not supported")
    if "note" in change and (not isinstance(change["note"], str) or len(change["note"]) > 64):
        raise ValueError("invalid optional note")
    return (
        op,
        eid,
        (
            valid_int(change["account"], 0, ACCOUNTS - 1),
            valid_int(change["day"], 0, DAYS - 1),
            valid_int(change[col], 0, 1_000_000),
        ),
    )


class Warehouse:
    def __init__(self, path=":memory:", n=100_000, seed=17):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)
        n = valid_int(n, 1, MAX_EVENTS)
        r = random.Random(seed)
        self.db.execute(
            "INSERT INTO snapshot(version,parent,schema_version,change_kind) VALUES(0,NULL,1,'initial')"
        )
        self.db.executemany("INSERT INTO account VALUES(?)", [(i,) for i in range(ACCOUNTS)])
        self.db.executemany("INSERT INTO day_spine VALUES(?)", [(d,) for d in range(DAYS)])
        self.db.executemany(
            "INSERT INTO event_revision VALUES(?,?,?,?,0,NULL)",
            ((i, r.randrange(ACCOUNTS), r.randrange(DAYS), r.randrange(1, 50000)) for i in range(n)),
        )
        v0 = self.oracle(0)
        self.db.executemany("INSERT INTO feature_revision VALUES(?,?,?,?,?,?,0,NULL)", v0)
        source = self.source_hash(0)
        feature = sha(v0)
        self.db.execute("INSERT INTO receipt VALUES(0,?,?,?,1)", (source, feature, feature))
        self.db.commit()
        self.version = 0
        self.n = n
        self.seed = seed

    def oracle(self, v):
        return self.db.execute(FULL_SQL, (v, v)).fetchall()

    def features(self, v):
        return self.db.execute(
            "SELECT account,day,daily_count,daily_amount,count7,amount30 FROM feature_revision WHERE"
            " valid_from<=? AND (valid_to IS NULL OR valid_to>?) ORDER BY account,day",
            (v, v),
        ).fetchall()

    def source_hash(self, v):
        return sha(
            self.db.execute(
                "SELECT event_id,account,day,amount_cents FROM event_revision WHERE valid_from<=? AND"
                " (valid_to IS NULL OR valid_to>?) ORDER BY event_id",
                (v, v),
            )
        )

    def get_event(self, eid):
        return self.db.execute(
            "SELECT account,day,amount_cents FROM event_revision WHERE event_id=? AND valid_to IS NULL",
            (eid,),
        ).fetchone()

    def affected(self, old, new):
        # Change is keyed by both OLD and NEW event time, including deletions.
        direct = {(x[0], x[1]) for x in (old, new) if x is not None}
        count7 = {(a, d + i) for a, d in direct for i in range(7) if d + i < DAYS}
        amount30 = {(a, d + i) for a, d in direct for i in range(30) if d + i < DAYS}
        return direct, count7, amount30

    def plan(self, changes, schema=None, strategy="adaptive", planner=None):
        parent = self.version
        prev = self.db.execute("SELECT schema_version FROM snapshot WHERE version=?", (parent,)).fetchone()[0]
        schema = prev if schema is None else schema
        if type(schema) is not int or schema not in (1, 2) or schema < prev:
            raise ValueError("unsupported schema version")
        if not isinstance(changes, list) or len(changes) > MAX_CHANGES:
            raise ValueError("bounded changes")
        normalized = [normalize(c, schema) for c in changes]
        if len({e for _, e, _ in normalized}) != len(normalized):
            raise ValueError("duplicate event id in CDC batch")
        direct = set()
        c7 = set()
        a30 = set()
        edges = []
        for op, eid, new in normalized:
            old = self.get_event(eid)
            if (op == "insert") != (old is None):
                raise ValueError("invalid CDC operation/existence")
            d, c, a = self.affected(old, new)
            direct |= d
            c7 |= c
            a30 |= a
            edges.append({"op": op, "id": eid, "old": old, "new": new})
        scope = {
            "direct_keys": len(direct),
            "affected_features": len(direct | c7 | a30),
            "accounts": len({a for a, d in direct | c7 | a30}),
            "change_count": len(changes),
            "initial_events": self.n,
        }
        if strategy not in ("incremental", "full", "static", "adaptive"):
            raise ValueError("unknown strategy")
        chosen = (
            ("full" if scope["affected_features"] >= 3000 else "incremental")
            if strategy == "static"
            else choose_strategy(scope, planner) if strategy == "adaptive" else strategy
        )
        rec = self.db.execute(
            "SELECT source_sha,feature_sha FROM receipt WHERE version=?", (parent,)
        ).fetchone()
        manifest = {
            "type": "LOCAL_SYNTHETIC_CORRECTION_PLAN",
            "parent": parent,
            "schema_version": schema,
            "scope": scope,
            "requested_strategy": strategy,
            "chosen": chosen,
            "edges": edges,
            "direct_keys": sorted(direct),
            "trailing7_keys": sorted(c7),
            "trailing30_keys": sorted(a30),
            "rollback": {
                "parent": parent,
                "source_sha256": rec[0],
                "feature_sha256": rec[1],
                "method": "retain previous revision; no destructive overwrite",
            },
            "planner_sha256": (
                hashlib.sha256(
                    json.dumps(planner, sort_keys=True, separators=(",", ":")).encode()
                ).hexdigest()
                if planner
                else None
            ),
        }
        manifest["plan_sha256"] = hashlib.sha256(
            json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        return manifest

    def apply(
        self,
        changes,
        schema=None,
        expected_parent=None,
        strategy="incremental",
        planner=None,
        approved_hash=None,
    ):
        if expected_parent is not None and expected_parent != self.version:
            raise ValueError("stale parent")
        if not isinstance(changes, list) or len(changes) > MAX_CHANGES:
            raise ValueError("bounded change batch")
        parent = self.version
        v = parent + 1
        prev = self.db.execute("SELECT schema_version FROM snapshot WHERE version=?", (parent,)).fetchone()[0]
        schema = prev if schema is None else schema
        if type(schema) is not int or schema not in (1, 2) or schema < prev:
            raise ValueError("unsupported schema version")
        normalized = [normalize(c, schema) for c in changes]
        if len({e for _, e, _ in normalized}) != len(normalized):
            raise ValueError("duplicate event id in CDC batch")
        old_rows = {eid: self.get_event(eid) for _, eid, _ in normalized}
        for op, eid, new in normalized:
            if (op == "insert") != (old_rows[eid] is None):
                raise ValueError("invalid CDC operation/existence")
        if (
            self.db.execute("SELECT COUNT(*) FROM event_revision WHERE valid_to IS NULL").fetchone()[0]
            + sum(op == "insert" for op, _, _ in normalized)
            - sum(op == "delete" for op, _, _ in normalized)
            > MAX_EVENTS
        ):
            raise ValueError("event limit")
        direct = set()
        c7 = set()
        a30 = set()
        for op, eid, new in normalized:
            d, c, a = self.affected(old_rows[eid], new)
            direct |= d
            c7 |= c
            a30 |= a
        scope = {
            "direct_keys": len(direct),
            "affected_features": len(direct | c7 | a30),
            "accounts": len({a for a, d in direct | c7 | a30}),
            "change_count": len(changes),
            "initial_events": self.n,
        }
        if strategy not in ("incremental", "full", "static", "adaptive"):
            raise ValueError("unknown strategy")
        chosen = strategy
        if strategy == "static":
            chosen = "full" if scope["affected_features"] >= 3000 else "incremental"
        if strategy == "adaptive":
            if not planner:
                raise ValueError("calibrated planner required")
            chosen = choose_strategy(scope, planner)
        manifest = self.plan(changes, schema, strategy, planner)
        if approved_hash is not None and approved_hash != manifest["plan_sha256"]:
            raise ValueError("approved manifest mismatch")
        try:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute(
                "INSERT INTO snapshot(version,parent,schema_version,change_kind) VALUES(?,?,?,?)",
                (v, parent, schema, "schema_adapter" if prev != schema else "cdc"),
            )
            for op, eid, new in normalized:
                old = old_rows[eid]
                d, c, a = self.affected(old, new)
                direct |= d
                c7 |= c
                a30 |= a
                if old is not None:
                    self.db.execute(
                        "UPDATE event_revision SET valid_to=? WHERE event_id=? AND valid_to IS NULL", (v, eid)
                    )
                if new is not None:
                    self.db.execute("INSERT INTO event_revision VALUES(?,?,?,?,?,NULL)", (eid, *new, v))
                self.db.execute(
                    "INSERT INTO changed_key VALUES(?,?,?,?,?,?,?)",
                    (
                        v,
                        eid,
                        old[0] if old else None,
                        old[1] if old else None,
                        new[0] if new else None,
                        new[1] if new else None,
                        op,
                    ),
                )
            changed = direct | c7 | a30

            def increment():
                base = {}
                scanned = 0
                for a, d in sorted(direct):
                    # Fetch precisely this key/day via composite index; count actual event rows returned.
                    rows = self.db.execute(
                        "SELECT amount_cents FROM event_revision INDEXED BY event_account_day_version WHERE"
                        " account=? AND day=? AND valid_from<=? AND (valid_to IS NULL OR valid_to>?)",
                        (a, d, v, v),
                    ).fetchall()
                    scanned += len(rows)
                    base[a, d] = (len(rows), sum(x[0] for x in rows))
                # Use persisted previous daily aggregates for unchanged dependencies; read once per impacted account.
                prior = {}
                for a in sorted({a for a, d in changed}):
                    prior.update(
                        {
                            (a, d): (cnt, amt, n7, m30)
                            for d, cnt, amt, n7, m30 in self.db.execute(
                                "SELECT day,daily_count,daily_amount,count7,amount30 FROM feature_revision"
                                " WHERE account=? AND valid_to IS NULL ORDER BY day",
                                (a,),
                            )
                        }
                    )
                daily = lambda a, d: base.get((a, d), prior[a, d][:2] if (a, d) in prior else (0, 0))
                updates = 0
                for a, d in sorted(changed):
                    old = prior[a, d]
                    cnt, amt = daily(a, d)
                    n7 = sum(daily(a, i)[0] for i in range(max(0, d - 6), d + 1)) if (a, d) in c7 else old[2]
                    m30 = (
                        sum(daily(a, i)[1] for i in range(max(0, d - 29), d + 1)) if (a, d) in a30 else old[3]
                    )
                    values = (cnt, amt, n7, m30)
                    if values != old:
                        self.db.execute(
                            "UPDATE feature_revision SET valid_to=? WHERE account=? AND day=? AND valid_to IS"
                            " NULL",
                            (v, a, d),
                        )
                        self.db.execute(
                            "INSERT INTO feature_revision VALUES(?,?,?,?,?,?,?,NULL)", (a, d, *values, v)
                        )
                        updates += 1
                return {
                    "event_rows_returned": scanned,
                    "prior_feature_rows_returned": len(prior),
                    "impacted_features": len(changed),
                    "revised_features": updates,
                }

            def full_candidate():
                # Distinct from oracle SQL window: grouped source sums and Python prefix differences,
                # then batched diff writes. This computes the complete snapshot independently.
                dense = {}
                for a, d, cnt, amt in self.db.execute(
                    "SELECT account,day,COUNT(*),SUM(amount_cents) FROM event_revision WHERE valid_from<=?"
                    " AND (valid_to IS NULL OR valid_to>?) GROUP BY account,day",
                    (v, v),
                ):
                    dense[a, d] = (cnt, amt)
                prior = {
                    (a, d): (cnt, amt, n7, m30)
                    for a, d, cnt, amt, n7, m30 in self.db.execute(
                        "SELECT account,day,daily_count,daily_amount,count7,amount30 FROM feature_revision"
                        " WHERE valid_to IS NULL"
                    )
                }
                updates = []
                for a in range(ACCOUNTS):
                    pc = [0]
                    pa = [0]
                    for d in range(DAYS):
                        cnt, amt = dense.get((a, d), (0, 0))
                        pc.append(pc[-1] + cnt)
                        pa.append(pa[-1] + amt)
                        values = (cnt, amt, pc[-1] - pc[max(0, d - 6)], pa[-1] - pa[max(0, d - 29)])
                        if values != prior[a, d]:
                            updates.append((a, d, *values))
                self.db.executemany(
                    "UPDATE feature_revision SET valid_to=? WHERE account=? AND day=? AND valid_to IS NULL",
                    ((v, a, d) for a, d, *_ in updates),
                )
                self.db.executemany(
                    "INSERT INTO feature_revision VALUES(?,?,?,?,?,?,?,NULL)", ((*row, v) for row in updates)
                )
                return {
                    "event_rows_returned": sum(cnt for cnt, amt in dense.values()),
                    "prior_feature_rows_returned": len(prior),
                    "impacted_features": len(changed),
                    "revised_features": len(updates),
                }

            inc, im = measure(increment if chosen == "incremental" else full_candidate)
            full, fm = measure(lambda: self.oracle(v))
            full_rows = self.db.execute(
                "SELECT COUNT(*) FROM event_revision WHERE valid_from<=? AND (valid_to IS NULL OR"
                " valid_to>?)",
                (v, v),
            ).fetchone()[0]
            actual = self.features(v)
            valid = actual == full
            if not valid:
                raise AssertionError("candidate rebuild differs from independent SQL oracle")
            src = self.source_hash(v)
            fsha = sha(actual)
            osha = sha(full)
            self.db.execute("INSERT INTO receipt VALUES(?,?,?,?,?)", (v, src, fsha, osha, int(valid)))
            self.db.execute(
                "INSERT INTO approval_manifest VALUES(?,?,?,?)",
                (
                    v,
                    manifest["plan_sha256"],
                    "LOCAL_REVIEW_ACK" if approved_hash else "LAB_AUTOMATION",
                    json.dumps(manifest, separators=(",", ":")),
                ),
            )
            self.db.commit()
            self.version = v
            feature_samples = [list(row) for row in actual if (row[0], row[1]) in changed][:12]
            return {
                "version": v,
                "parent": parent,
                "schema_version": schema,
                "changes": len(changes),
                "dag": DAG,
                "affected_daily": [list(x) for x in sorted(direct)],
                "affected_count7": len(c7),
                "affected_amount30": len(a30),
                "incremental": {**inc, **im},
                "candidate": {**inc, **im},
                "planner": {"strategy": strategy, "chosen": chosen, "scope": scope},
                "approval": {
                    "plan_sha256": manifest["plan_sha256"],
                    "approval_kind": "LOCAL_REVIEW_ACK" if approved_hash else "LAB_AUTOMATION",
                    "rollback": manifest["rollback"],
                },
                "full": {"event_rows_represented": full_rows, "feature_rows": len(full), **fm},
                "equal": valid,
                "source_sha256": src,
                "feature_sha256": fsha,
                "oracle_sha256": osha,
                "samples": feature_samples,
                "metrics_scope": (
                    "Wall/Python traced allocation of chosen candidate calculation+feature write vs"
                    " independent full SQL calculation + fetch; excludes common input CDC transaction,"
                    " snapshots hashing, and oracle comparison; counts returned source/feature rows not"
                    " SQLite pages"
                ),
            }
        except BaseException:
            self.db.rollback()
            raise

    def snapshot(self, v):
        valid_int(v, 0, self.version)
        return {
            "version": v,
            "source_sha256": self.source_hash(v),
            "feature_sha256": sha(self.features(v)),
            "feature_rows": len(self.features(v)),
        }

    def close(self):
        self.db.close()


def scenario(name, w):
    # User chooses bounded predefined operations; no upload or SQL.
    v = w.version
    n = w.n
    schema = w.db.execute("SELECT schema_version FROM snapshot WHERE version=?", (v,)).fetchone()[0]

    def update(e, a, d, m):
        return {
            "op": "update",
            "id": e,
            "account": a,
            "day": d,
            ("amount_cents" if schema == 1 else "value_minor"): m,
        }

    def insert(e, a, d, m):
        return {**update(e, a, d, m), "op": "insert"}

    if name == "late":
        return [insert(n + 1000 + v, 3, 0, 12345)], schema
    if name == "deletion":
        return [{"op": "delete", "id": min(20 + v, n - 1)}], schema
    if name == "move":
        return [update(min(10 + v, n - 1), 11, 89, 65432)], schema
    if name == "schema":
        return [], 2
    if name == "boundary":
        return [insert(n + 2000 + v, 4, 89, 999)], schema
    if name == "batch":
        return [
            update(i, (i * 7) % ACCOUNTS, (i * 11) % DAYS, 100 + i)
            for (i,) in w.db.execute(
                "SELECT event_id FROM event_revision WHERE valid_to IS NULL ORDER BY event_id LIMIT 120"
            )
        ], schema
    raise ValueError("unknown scenario")


SCENARIOS = ("late", "deletion", "move", "schema", "boundary", "batch")


def choose_strategy(scope, planner):
    # Linear predictions on exact impacted feature count, with size and account coverage.
    x = [
        1.0,
        scope["affected_features"] / 10800,
        scope["accounts"] / 120,
        scope["direct_keys"] / 10800,
        scope["initial_events"] / 100000,
    ]
    estimates = {
        name: sum(a * b for a, b in zip(x, coefs)) for name, coefs in planner["coefficients"].items()
    }
    return min(estimates, key=estimates.get)
