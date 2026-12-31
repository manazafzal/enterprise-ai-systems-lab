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
SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE snapshot(version INTEGER PRIMARY KEY,parent INTEGER REFERENCES snapshot(version),schema_version INTEGER NOT NULL,change_kind TEXT NOT NULL,recorded_at_us INTEGER NOT NULL UNIQUE CHECK(recorded_at_us>0),created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE warehouse_head(singleton INTEGER PRIMARY KEY CHECK(singleton=1),version INTEGER NOT NULL REFERENCES snapshot(version),initial_events INTEGER NOT NULL,seed INTEGER NOT NULL);
CREATE TABLE account_digest(version INTEGER NOT NULL REFERENCES snapshot(version),account INTEGER NOT NULL,source_sha TEXT NOT NULL,feature_sha TEXT NOT NULL,PRIMARY KEY(version,account));
CREATE TABLE rebuild_audit(version INTEGER NOT NULL REFERENCES snapshot(version),checked_at_us INTEGER NOT NULL,expected_source_sha TEXT NOT NULL,expected_feature_sha TEXT NOT NULL,actual_source_sha TEXT NOT NULL,actual_feature_sha TEXT NOT NULL,oracle_sha TEXT NOT NULL,account_digests_match INTEGER NOT NULL CHECK(account_digests_match IN (0,1)),result TEXT NOT NULL CHECK(result IN ('PASS','FAIL')),PRIMARY KEY(version,checked_at_us));
CREATE TABLE event_revision(event_id INTEGER NOT NULL,account INTEGER NOT NULL CHECK(account>=0),day INTEGER NOT NULL CHECK(day>=0 AND day<90),amount_cents INTEGER NOT NULL CHECK(amount_cents>=0),valid_from INTEGER NOT NULL REFERENCES snapshot(version),valid_to INTEGER REFERENCES snapshot(version),PRIMARY KEY(event_id,valid_from),CHECK(valid_to IS NULL OR valid_to>valid_from));
CREATE UNIQUE INDEX one_current_event ON event_revision(event_id) WHERE valid_to IS NULL;
CREATE INDEX event_account_day_version ON event_revision(account,day,valid_from,valid_to);
CREATE TABLE account(id INTEGER PRIMARY KEY);
CREATE TABLE day_spine(day INTEGER PRIMARY KEY);
CREATE TABLE feature_revision(account INTEGER NOT NULL,day INTEGER NOT NULL,daily_count INTEGER NOT NULL,daily_amount INTEGER NOT NULL,count7 INTEGER NOT NULL,amount30 INTEGER NOT NULL,valid_from INTEGER NOT NULL REFERENCES snapshot(version),valid_to INTEGER REFERENCES snapshot(version),PRIMARY KEY(account,day,valid_from),CHECK(valid_to IS NULL OR valid_to>valid_from));
CREATE UNIQUE INDEX one_current_feature ON feature_revision(account,day) WHERE valid_to IS NULL;
CREATE INDEX features_by_account_day ON feature_revision(account,day,valid_from,valid_to);
CREATE TABLE changed_key(version INTEGER NOT NULL REFERENCES snapshot(version),event_id INTEGER NOT NULL,old_account INTEGER,old_day INTEGER,new_account INTEGER,new_day INTEGER,op TEXT NOT NULL,PRIMARY KEY(version,event_id));
CREATE TABLE receipt(version INTEGER PRIMARY KEY REFERENCES snapshot(version),source_sha TEXT NOT NULL,feature_sha TEXT NOT NULL,oracle_sha TEXT NOT NULL,valid INTEGER NOT NULL CHECK(valid IN (0,1)));
CREATE TABLE receipt_root(version INTEGER PRIMARY KEY REFERENCES snapshot(version),source_root TEXT NOT NULL,feature_root TEXT NOT NULL,digest_kind TEXT NOT NULL CHECK(digest_kind IN ('GLOBAL_SHA256','ACCOUNT_ROOT_V1')));
CREATE TABLE approval_manifest(version INTEGER PRIMARY KEY REFERENCES snapshot(version),plan_sha TEXT NOT NULL,approval_kind TEXT NOT NULL,manifest_json TEXT NOT NULL);
CREATE TRIGGER event_values_immutable BEFORE UPDATE OF event_id,account,day,amount_cents,valid_from ON event_revision BEGIN SELECT RAISE(ABORT,'event revision values immutable'); END;
CREATE TRIGGER event_interval_close_once BEFORE UPDATE OF valid_to ON event_revision WHEN OLD.valid_to IS NOT NULL OR NEW.valid_to IS NULL BEGIN SELECT RAISE(ABORT,'event validity may close only once'); END;
CREATE TRIGGER event_revision_no_delete BEFORE DELETE ON event_revision BEGIN SELECT RAISE(ABORT,'event revision immutable'); END;
CREATE TRIGGER change_ledger_no_update BEFORE UPDATE ON changed_key BEGIN SELECT RAISE(ABORT,'change ledger immutable'); END;
CREATE TRIGGER change_ledger_no_delete BEFORE DELETE ON changed_key BEGIN SELECT RAISE(ABORT,'change ledger immutable'); END;
CREATE TRIGGER snapshot_no_update BEFORE UPDATE ON snapshot BEGIN SELECT RAISE(ABORT,'versioned evidence immutable'); END;
CREATE TRIGGER snapshot_no_delete BEFORE DELETE ON snapshot BEGIN SELECT RAISE(ABORT,'versioned evidence immutable'); END;
CREATE TRIGGER receipt_no_update BEFORE UPDATE ON receipt BEGIN SELECT RAISE(ABORT,'versioned evidence immutable'); END;
CREATE TRIGGER receipt_no_delete BEFORE DELETE ON receipt BEGIN SELECT RAISE(ABORT,'versioned evidence immutable'); END;
CREATE TRIGGER receipt_root_no_update BEFORE UPDATE ON receipt_root BEGIN SELECT RAISE(ABORT,'versioned evidence immutable'); END;
CREATE TRIGGER receipt_root_no_delete BEFORE DELETE ON receipt_root BEGIN SELECT RAISE(ABORT,'versioned evidence immutable'); END;
CREATE TRIGGER account_digest_no_update BEFORE UPDATE ON account_digest BEGIN SELECT RAISE(ABORT,'versioned evidence immutable'); END;
CREATE TRIGGER account_digest_no_delete BEFORE DELETE ON account_digest BEGIN SELECT RAISE(ABORT,'versioned evidence immutable'); END;
CREATE TRIGGER approval_manifest_no_update BEFORE UPDATE ON approval_manifest BEGIN SELECT RAISE(ABORT,'versioned evidence immutable'); END;
CREATE TRIGGER approval_manifest_no_delete BEFORE DELETE ON approval_manifest BEGIN SELECT RAISE(ABORT,'versioned evidence immutable'); END;
CREATE TRIGGER rebuild_audit_no_update BEFORE UPDATE ON rebuild_audit BEGIN SELECT RAISE(ABORT,'versioned evidence immutable'); END;
CREATE TRIGGER rebuild_audit_no_delete BEFORE DELETE ON rebuild_audit BEGIN SELECT RAISE(ABORT,'versioned evidence immutable'); END;
"""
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
        h.update(json.dumps(list(row), separators=(',', ':')).encode() + b'\n')
    return h.hexdigest()


def measure(fn):
    tracemalloc.start()
    start = time.perf_counter()
    try:
        value = fn()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return value, {
        "wall_ms": round((time.perf_counter() - start) * 1000, 3),
        "python_peak_bytes": peak,
    }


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
        self.db = sqlite3.connect(path, timeout=0.25)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA busy_timeout=250")
        self.db.execute("PRAGMA synchronous=FULL")
        try:
            if str(path) != ":memory:":
                self._retry_busy(lambda: self.db.execute("PRAGMA journal_mode=WAL").fetchone())
            self._begin_write()
            exists = self.db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='snapshot'"
            ).fetchone()
            if exists:
                if not self.db.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='warehouse_head'"
                ).fetchone():
                    raise ValueError("legacy warehouse database: export/rebuild explicitly")
                _, self.n, self.seed = self.db.execute(
                    "SELECT version,initial_events,seed FROM warehouse_head WHERE singleton=1"
                ).fetchone()
                self.db.commit()
                return
            # executescript implicitly commits transactions; execute each static schema statement instead.
            statement = ''
            for line in SCHEMA.splitlines(keepends=True):
                statement += line
                if sqlite3.complete_statement(statement):
                    if statement.strip() and not statement.strip().startswith('PRAGMA'):
                        self.db.execute(statement)
                    statement = ''
            if statement.strip():
                raise RuntimeError('incomplete static schema')
            n = valid_int(n, 1, MAX_EVENTS)
            seed = valid_int(seed, -2_000_000_000, 2_000_000_000)
            r = random.Random(seed)
            self.db.execute(
                "INSERT INTO snapshot(version,parent,schema_version,change_kind,recorded_at_us) VALUES(0,NULL,1,'initial',?)",
                (time.time_ns() // 1000,),
            )
            self.db.execute("INSERT INTO warehouse_head VALUES(1,0,?,?)", (n, seed))
            self.db.executemany("INSERT INTO account VALUES(?)", [(i,) for i in range(ACCOUNTS)])
            self.db.executemany("INSERT INTO day_spine VALUES(?)", [(d,) for d in range(DAYS)])
            self.db.executemany(
                "INSERT INTO event_revision VALUES(?,?,?,?,0,NULL)",
                (
                    (i, r.randrange(ACCOUNTS), r.randrange(DAYS), r.randrange(1, 50000))
                    for i in range(n)
                ),
            )
            v0 = self.oracle(0)
            self.db.executemany("INSERT INTO feature_revision VALUES(?,?,?,?,?,?,0,NULL)", v0)
            source = self.source_hash(0)
            feature = sha(v0)
            self.db.execute("INSERT INTO receipt VALUES(0,?,?,?,1)", (source, feature, feature))
            self._digest_accounts(0, range(ACCOUNTS))
            self.db.execute(
                "INSERT INTO receipt_root VALUES(?,?,?,?)",
                (0, *self._roots(self.account_digests(0)), "GLOBAL_SHA256"),
            )
            self.db.commit()
            self.n = n
            self.seed = seed
        except BaseException:
            self.db.rollback()
            self.db.close()
            raise

    def _retry_busy(self, operation):
        # Bounded native busy timeout per attempt; jitter prevents synchronized writers.
        start = time.perf_counter()
        retries = 0
        for attempt in range(5):
            try:
                return operation(), {
                    "lock_retries": retries,
                    "lock_wait_ms": round((time.perf_counter() - start) * 1000, 3),
                }
            except sqlite3.OperationalError as exc:
                code = getattr(exc, 'sqlite_errorcode', 0) & 0xFF
                if code not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED) or attempt == 4:
                    raise
                retries += 1
                time.sleep(random.SystemRandom().uniform(0.012, 0.035) * (attempt + 1))
        raise AssertionError('unreachable retry state')

    def _begin_write(self):
        _, stats = self._retry_busy(lambda: self.db.execute("BEGIN IMMEDIATE"))
        return stats

    @property
    def version(self):
        return self.db.execute("SELECT version FROM warehouse_head WHERE singleton=1").fetchone()[0]

    def _account_pair(self, v, a):
        source = self.db.execute(
            "SELECT event_id,account,day,amount_cents FROM event_revision WHERE account=? AND valid_from<=? AND (valid_to IS NULL OR valid_to>?) ORDER BY event_id",
            (a, v, v),
        )
        feature = self.db.execute(
            "SELECT account,day,daily_count,daily_amount,count7,amount30 FROM feature_revision WHERE account=? AND valid_from<=? AND (valid_to IS NULL OR valid_to>?) ORDER BY day",
            (a, v, v),
        )
        return sha(source), sha(feature)

    def _digest_accounts(self, v, accounts):
        for a in sorted(accounts):
            self.db.execute(
                "INSERT INTO account_digest VALUES(?,?,?,?)", (v, a, *self._account_pair(v, a))
            )

    def account_digests(self, v):
        valid_int(v, 0, self.version)
        return self._account_digests_locked(v)

    def _account_digests_locked(self, v):
        return self.db.execute(
            "SELECT account,source_sha,feature_sha FROM account_digest WHERE version<=? AND version=(SELECT MAX(x.version) FROM account_digest x WHERE x.account=account_digest.account AND x.version<=?) ORDER BY account",
            (v, v),
        ).fetchall()

    @staticmethod
    def _roots(pairs):
        # Domain-separated ordered root over 120 account leaves; not a binary Merkle proof tree.
        source = sha([("source-account-root-v1",), *((a, src) for a, src, _ in pairs)])
        feature = sha([("feature-account-root-v1",), *((a, feat) for a, _, feat in pairs)])
        return source, feature

    def _oracle_account(self, v, account):
        # Independent SQL rolling-window rebuild restricted to the affected account.
        sql = FULL_SQL.replace(
            "WHERE valid_from<=? AND (valid_to IS NULL OR valid_to>?) GROUP BY account,day",
            "WHERE valid_from<=? AND (valid_to IS NULL OR valid_to>?) AND account=? GROUP BY account,day",
        ).replace(
            " FROM account a CROSS JOIN day_spine d LEFT JOIN daily x ON x.account=a.id AND x.day=d.day",
            " FROM account a CROSS JOIN day_spine d LEFT JOIN daily x ON x.account=a.id AND x.day=d.day WHERE a.id=?",
        )
        return self.db.execute(sql, (v, v, account, account)).fetchall()

    def known_version(self, recorded_at_us):
        valid_int(recorded_at_us, 0, 2**63 - 1)
        row = self.db.execute(
            "SELECT MAX(version) FROM snapshot WHERE recorded_at_us<=?", (recorded_at_us,)
        ).fetchone()[0]
        if row is None:
            raise ValueError("before initial recorded snapshot")
        return row

    def as_of(self, account, effective_day, recorded_at_us):
        # Effective time is the original synthetic calendar's day offset, not a historical real calendar.
        valid_int(account, 0, ACCOUNTS - 1)
        valid_int(effective_day, 0, DAYS - 1)
        v = self.known_version(recorded_at_us)
        row = self.db.execute(
            "SELECT daily_count,daily_amount,count7,amount30 FROM feature_revision WHERE account=? AND day=? AND valid_from<=? AND (valid_to IS NULL OR valid_to>?)",
            (account, effective_day, v, v),
        ).fetchone()
        return {
            "version": v,
            "effective_day": effective_day,
            "recorded_at_us": recorded_at_us,
            "values": row,
        }

    def audit(self, v=None):
        # Separate full window-function rebuild. Record result rather than mutating historical receipts.
        self._begin_write()
        try:
            v = self.version if v is None else valid_int(v, 0, self.version)
            exp = self.db.execute(
                "SELECT source_sha,feature_sha FROM receipt WHERE version=?", (v,)
            ).fetchone()
            source = self.source_hash(v)
            feature = sha(self.features(v))
            oracle = sha(self.oracle(v))
            pairs = self.account_digests(v)
            check = len(pairs) == ACCOUNTS and all(
                (src, feat) == self._account_pair(v, a) for a, src, feat in pairs
            )
            stored = self.db.execute(
                "SELECT source_root,feature_root,digest_kind FROM receipt_root WHERE version=?",
                (v,),
            ).fetchone()
            roots_match = stored is not None and tuple(stored[:2]) == self._roots(pairs)
            # GLOBAL_SHA256 retains legacy exact hashes; ACCOUNT_ROOT_V1 intentionally omitted global scans at commit.
            global_match = stored is not None and (
                stored[2] == "ACCOUNT_ROOT_V1" or exp == (source, feature)
            )
            passed = global_match and feature == oracle and check and roots_match
            t = time.time_ns() // 1000
            while self.db.execute(
                "SELECT 1 FROM rebuild_audit WHERE version=? AND checked_at_us=?", (v, t)
            ).fetchone():
                t += 1
            status = "PASS" if passed else "FAIL"
            self.db.execute(
                "INSERT INTO rebuild_audit VALUES(?,?,?,?,?,?,?,?,?)",
                (v, t, *exp, source, feature, oracle, int(check), status),
            )
            self.db.commit()
            return {
                "version": v,
                "checked_at_us": t,
                "result": status,
                "source_sha256": source,
                "feature_sha256": feature,
                "oracle_sha256": oracle,
                "account_digests_match": check,
                "receipt_roots_match": roots_match,
            }
        except BaseException:
            self.db.rollback()
            raise

    def oracle(self, v):
        return self.db.execute(FULL_SQL, (v, v)).fetchall()

    def features(self, v):
        return self.db.execute(
            "SELECT account,day,daily_count,daily_amount,count7,amount30 FROM feature_revision WHERE valid_from<=? AND (valid_to IS NULL OR valid_to>?) ORDER BY account,day",
            (v, v),
        ).fetchall()

    def source_hash(self, v):
        return sha(
            self.db.execute(
                "SELECT event_id,account,day,amount_cents FROM event_revision WHERE valid_from<=? AND (valid_to IS NULL OR valid_to>?) ORDER BY event_id",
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
        if self.db.in_transaction:
            return self._plan_locked(changes, schema, strategy, planner)
        self.db.execute("BEGIN")
        try:
            result = self._plan_locked(changes, schema, strategy, planner)
            self.db.commit()
            return result
        except BaseException:
            self.db.rollback()
            raise

    def _plan_locked(self, changes, schema=None, strategy="adaptive", planner=None):
        parent = self.version
        prev = self.db.execute(
            "SELECT schema_version FROM snapshot WHERE version=?", (parent,)
        ).fetchone()[0]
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
        if strategy == "adaptive" and not planner:
            raise ValueError("calibrated planner required")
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
                    json.dumps(planner, sort_keys=True, separators=(',', ':')).encode()
                ).hexdigest()
                if planner
                else None
            ),
        }
        if rec[0] == '' or rec[1] == '':
            roots = self.db.execute(
                "SELECT source_root,feature_root,digest_kind FROM receipt_root WHERE version=?",
                (parent,),
            ).fetchone()
            manifest["rollback"].update(
                source_root=roots[0], feature_root=roots[1], digest_kind=roots[2]
            )
        manifest["plan_sha256"] = hashlib.sha256(
            json.dumps(manifest, sort_keys=True, separators=(',', ':')).encode()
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
        verify_mode="full",
    ):
        started = time.perf_counter()
        profile = self._begin_write()
        phase = time.perf_counter()
        try:
            if expected_parent is not None:
                valid_int(expected_parent, 0, 2**63 - 1)
                if expected_parent != self.version:
                    raise ValueError("stale parent")
            if not isinstance(changes, list) or len(changes) > MAX_CHANGES:
                raise ValueError("bounded change batch")
            parent = self.version
            v = parent + 1
            prev = self.db.execute(
                "SELECT schema_version FROM snapshot WHERE version=?", (parent,)
            ).fetchone()[0]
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
                self.db.execute(
                    "SELECT COUNT(*) FROM event_revision WHERE valid_to IS NULL"
                ).fetchone()[0]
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
            if verify_mode not in ("full", "deferred", "affected"):
                raise ValueError("invalid verification mode")
            if self.db.execute(
                "SELECT 1 FROM rebuild_audit WHERE result='FAIL' LIMIT 1"
            ).fetchone():
                raise ValueError("independent audit failed; manual reconciliation required")
            pending = self.db.execute(
                "SELECT COUNT(*) FROM receipt r WHERE valid=0 AND NOT EXISTS(SELECT 1 FROM rebuild_audit a WHERE a.version=r.version AND a.result='PASS')"
            ).fetchone()[0]
            if pending >= 8:
                raise ValueError("audit backlog limit reached")
            prior_ts = self.db.execute(
                "SELECT recorded_at_us FROM snapshot WHERE version=?", (parent,)
            ).fetchone()[0]
            recorded_at_us = max(time.time_ns() // 1000, prior_ts + 1)
            profile["preflight_ms"] = round((time.perf_counter() - phase) * 1000, 3)
            phase = time.perf_counter()
            self.db.execute(
                "INSERT INTO snapshot(version,parent,schema_version,change_kind,recorded_at_us) VALUES(?,?,?,?,?)",
                (v, parent, schema, "schema_adapter" if prev != schema else "cdc", recorded_at_us),
            )
            for op, eid, new in normalized:
                old = old_rows[eid]
                d, c, a = self.affected(old, new)
                direct |= d
                c7 |= c
                a30 |= a
                if old is not None:
                    self.db.execute(
                        "UPDATE event_revision SET valid_to=? WHERE event_id=? AND valid_to IS NULL",
                        (v, eid),
                    )
                if new is not None:
                    self.db.execute(
                        "INSERT INTO event_revision VALUES(?,?,?,?,?,NULL)", (eid, *new, v)
                    )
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
            profile["revision_write_ms"] = round((time.perf_counter() - phase) * 1000, 3)

            def increment():
                base = {}
                scanned = 0
                for a, d in sorted(direct):
                    # Fetch precisely this key/day via composite index; count actual event rows returned.
                    rows = self.db.execute(
                        "SELECT amount_cents FROM event_revision INDEXED BY event_account_day_version WHERE account=? AND day=? AND valid_from<=? AND (valid_to IS NULL OR valid_to>?)",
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
                                "SELECT day,daily_count,daily_amount,count7,amount30 FROM feature_revision WHERE account=? AND valid_to IS NULL ORDER BY day",
                                (a,),
                            )
                        }
                    )
                daily = lambda a, d: base.get(
                    (a, d), prior[a, d][:2] if (a, d) in prior else (0, 0)
                )
                updates = 0
                for a, d in sorted(changed):
                    old = prior[a, d]
                    cnt, amt = daily(a, d)
                    n7 = (
                        sum(daily(a, i)[0] for i in range(max(0, d - 6), d + 1))
                        if (a, d) in c7
                        else old[2]
                    )
                    m30 = (
                        sum(daily(a, i)[1] for i in range(max(0, d - 29), d + 1))
                        if (a, d) in a30
                        else old[3]
                    )
                    values = (cnt, amt, n7, m30)
                    if values != old:
                        self.db.execute(
                            "UPDATE feature_revision SET valid_to=? WHERE account=? AND day=? AND valid_to IS NULL",
                            (v, a, d),
                        )
                        self.db.execute(
                            "INSERT INTO feature_revision VALUES(?,?,?,?,?,?,?,NULL)",
                            (a, d, *values, v),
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
                    "SELECT account,day,COUNT(*),SUM(amount_cents) FROM event_revision WHERE valid_from<=? AND (valid_to IS NULL OR valid_to>?) GROUP BY account,day",
                    (v, v),
                ):
                    dense[a, d] = (cnt, amt)
                prior = {
                    (a, d): (cnt, amt, n7, m30)
                    for a, d, cnt, amt, n7, m30 in self.db.execute(
                        "SELECT account,day,daily_count,daily_amount,count7,amount30 FROM feature_revision WHERE valid_to IS NULL"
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
                    "INSERT INTO feature_revision VALUES(?,?,?,?,?,?,?,NULL)",
                    ((*row, v) for row in updates),
                )
                return {
                    "event_rows_returned": sum(cnt for cnt, amt in dense.values()),
                    "prior_feature_rows_returned": len(prior),
                    "impacted_features": len(changed),
                    "revised_features": len(updates),
                }

            inc, im = measure(increment if chosen == "incremental" else full_candidate)
            profile["candidate_ms"] = im["wall_ms"]
            phase = time.perf_counter()
            impacted = {a for a, d in changed}
            self._digest_accounts(v, impacted)
            profile["account_digest_ms"] = round((time.perf_counter() - phase) * 1000, 3)
            phase = time.perf_counter()
            roots = self._roots(self._account_digests_locked(v))
            profile["account_root_ms"] = round((time.perf_counter() - phase) * 1000, 3)
            kind = "ACCOUNT_ROOT_V1" if verify_mode == "affected" else "GLOBAL_SHA256"
            phase = time.perf_counter()
            if verify_mode == "affected":
                actual = []
                src = None
                fsha = None
            else:
                actual = self.features(v)
                src = self.source_hash(v)
                fsha = sha(actual)
            profile["global_hashes_ms"] = round((time.perf_counter() - phase) * 1000, 3)
            phase = time.perf_counter()
            if verify_mode == "full":
                full, fm = measure(lambda: self.oracle(v))
                valid = actual == full
                if not valid:
                    raise AssertionError("candidate rebuild differs from independent SQL oracle")
                osha = sha(full)
                full_rows = self.db.execute(
                    "SELECT COUNT(*) FROM event_revision WHERE valid_from<=? AND (valid_to IS NULL OR valid_to>?)",
                    (v, v),
                ).fetchone()[0]
            elif verify_mode == "affected":
                for a in sorted(impacted):
                    rows = self.db.execute(
                        "SELECT account,day,daily_count,daily_amount,count7,amount30 FROM feature_revision WHERE account=? AND valid_from<=? AND (valid_to IS NULL OR valid_to>?) ORDER BY day",
                        (a, v, v),
                    ).fetchall()
                    if rows != self._oracle_account(v, a):
                        raise AssertionError("affected account differs from independent SQL oracle")
                    actual.extend(rows)
                full = []
                fm = {}
                full_rows = None
                valid = None
                osha = None
            else:
                full = []
                fm = {}
                full_rows = None
                valid = None
                osha = None
            profile["independent_oracle_ms"] = round((time.perf_counter() - phase) * 1000, 3)
            phase = time.perf_counter()
            self.db.execute(
                "INSERT INTO receipt VALUES(?,?,?,?,?)",
                (v, src or '', fsha or '', osha or '', int(valid is True)),
            )
            self.db.execute("INSERT INTO receipt_root VALUES(?,?,?,?)", (v, *roots, kind))
            self.db.execute(
                "INSERT INTO approval_manifest VALUES(?,?,?,?)",
                (
                    v,
                    manifest["plan_sha256"],
                    "LOCAL_REVIEW_ACK" if approved_hash else "LAB_AUTOMATION",
                    json.dumps(manifest, separators=(',', ':')),
                ),
            )
            self.db.execute(
                "UPDATE warehouse_head SET version=? WHERE singleton=1 AND version=?", (v, parent)
            )
            self.db.commit()
            profile["receipt_commit_ms"] = round((time.perf_counter() - phase) * 1000, 3)
            profile["total_apply_ms"] = round((time.perf_counter() - started) * 1000, 3)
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
                "full": {
                    "event_rows_represented": full_rows,
                    "feature_rows": len(full) if valid is not None else None,
                    **fm,
                },
                "verification_status": (
                    "VERIFIED"
                    if valid
                    else (
                        "AFFECTED_ACCOUNTS_VERIFIED_PENDING_FULL"
                        if verify_mode == "affected"
                        else "PENDING_INDEPENDENT_AUDIT"
                    )
                ),
                "source_account_root": roots[0],
                "feature_account_root": roots[1],
                "digest_kind": kind,
                "recorded_at_us": recorded_at_us,
                "profile": profile,
                "equal": valid,
                "source_sha256": src,
                "feature_sha256": fsha,
                "oracle_sha256": osha,
                "samples": feature_samples,
                "metrics_scope": "Wall/Python traced allocation of chosen candidate calculation+feature write vs independent full SQL calculation + fetch; excludes common input CDC transaction, snapshots hashing, and oracle comparison; counts returned source/feature rows not SQLite pages",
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
        name: sum(a * b for a, b in zip(x, coefs))
        for name, coefs in planner["coefficients"].items()
    }
    return min(estimates, key=estimates.get)
