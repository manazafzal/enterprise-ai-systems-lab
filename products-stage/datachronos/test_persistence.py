"""Regression coverage for the original synthetic Warehouse persistence path."""

import multiprocessing as mp
import os
import sqlite3
import signal
import json
import time
import threading
import pathlib
import tempfile
import unittest
from engine import Warehouse


def worker(path, operation, ready, start, result):
    try:
        w = Warehouse(path)
        ready.put(w.version)
        start.wait(10)
        rec = w.apply([operation])
        result.put(('ok', rec['parent'], rec['version']))
        w.close()
    except Exception as exc:
        result.put(('error', repr(exc)))


def crash_worker(path, operation, ready, start, result):
    w = Warehouse(path)
    ready.put(w.version)
    start.wait(10)
    w.oracle = lambda _: os.kill(os.getpid(), signal.SIGKILL)
    w.apply([operation])
    result.put('unexpected commit')


def insert(eid, day):
    return dict(op='insert', id=eid, account=3, day=day, amount_cents=12345)


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = str(pathlib.Path(self.temp.name) / 'warehouse.sqlite3')
        self.w = Warehouse(self.path, n=1000, seed=71)

    def tearDown(self):
        self.w.close()
        self.temp.cleanup()

    def test_reopen_retains_head_and_original_digest(self):
        original = self.w.snapshot(0)
        self.w.apply([insert(8000, 0)])
        second = Warehouse(self.path)
        try:
            self.assertEqual(second.version, 1)
            self.assertEqual(second.snapshot(0), original)
            second.apply([insert(8001, 4)])
            self.assertEqual(self.w.version, 2)
            self.assertEqual(self.w.features(2), self.w.oracle(2))
            with self.assertRaises(ValueError):
                second.apply([], expected_parent=1)
        finally:
            second.close()

    def test_two_processes_serialize_with_transaction_owned_head(self):
        ctx = mp.get_context('spawn')
        ready, result, start = ctx.Queue(), ctx.Queue(), ctx.Event()
        procs = [
            ctx.Process(target=worker, args=(self.path, insert(8100 + i, i), ready, start, result))
            for i in range(2)
        ]
        try:
            for p in procs:
                p.start()
            self.assertEqual(sorted(ready.get(timeout=6) for p in procs), [0, 0])
            start.set()
            self.assertEqual(
                sorted(result.get(timeout=10) for p in procs), [('ok', 0, 1), ('ok', 1, 2)]
            )
            self.assertEqual(self.w.version, 2)
            self.assertEqual(self.w.features(2), self.w.oracle(2))
            self.assertIsNotNone(self.w.get_event(8100))
            self.assertIsNotNone(self.w.get_event(8101))
        finally:
            for p in procs:
                p.join(1)
                if p.is_alive():
                    p.terminate()
                    p.join()

    def test_process_crash_rolls_back_and_restarts(self):
        ctx = mp.get_context('spawn')
        ready, result, start = ctx.Queue(), ctx.Queue(), ctx.Event()
        proc = ctx.Process(
            target=crash_worker, args=(self.path, insert(8200, 2), ready, start, result)
        )
        before = self.w.snapshot(0)
        try:
            proc.start()
            self.assertEqual(ready.get(timeout=6), 0)
            start.set()
            proc.join(10)
            self.assertEqual(proc.exitcode, -signal.SIGKILL)
            self.assertEqual(self.w.version, 0)
            self.assertEqual(self.w.snapshot(0), before)
            self.assertIsNone(self.w.get_event(8200))
            self.assertEqual(
                self.w.db.execute("SELECT count(*) FROM snapshot WHERE version>0").fetchone()[0], 0
            )
            self.assertEqual(
                self.w.db.execute("SELECT count(*) FROM receipt WHERE version>0").fetchone()[0], 0
            )
            self.assertEqual(
                self.w.db.execute(
                    "SELECT count(*) FROM event_revision WHERE valid_from>0"
                ).fetchone()[0],
                0,
            )
            self.assertEqual(
                json.dumps(self.w.snapshot(0), sort_keys=True), json.dumps(before, sort_keys=True)
            )
            self.w.apply([insert(8200, 2)])
            self.assertEqual(self.w.features(1), self.w.oracle(1))
        finally:
            if proc.is_alive():
                proc.terminate()
                proc.join()

    def test_effective_recorded_time_and_digests(self):
        t0 = self.w.db.execute("SELECT recorded_at_us FROM snapshot WHERE version=0").fetchone()[0]
        before = self.w.as_of(3, 0, t0)
        rec = self.w.apply([insert(8300, 0)], expected_parent=0, verify_mode="deferred")
        self.assertIsNone(rec['equal'])
        self.assertEqual(rec['verification_status'], 'PENDING_INDEPENDENT_AUDIT')
        self.assertEqual(self.w.as_of(3, 0, t0), before)
        after = self.w.as_of(3, 0, rec['recorded_at_us'])
        self.assertEqual(after['values'][0], before['values'][0] + 1)
        self.assertEqual(after['values'][1], before['values'][1] + 12345)
        self.assertEqual(self.w.audit(1)['result'], 'PASS')
        self.assertTrue(self.w.audit(1)['account_digests_match'])
        self.assertEqual(len(self.w.account_digests(1)), 120)
        self.assertEqual(
            self.w.db.execute("SELECT COUNT(*) FROM account_digest WHERE version=1").fetchone()[0],
            1,
        )

    def test_audit_detects_corruption_and_freezes(self):
        self.w.apply([insert(8400, 0)], verify_mode="deferred")
        # Controlled local corruption: changed stored feature value, no source change.
        self.w.db.execute(
            "UPDATE feature_revision SET daily_amount=daily_amount+1 WHERE account=3 AND day=0 AND valid_to IS NULL"
        )
        self.w.db.commit()
        audit = self.w.audit(1)
        self.assertEqual(audit['result'], 'FAIL')
        self.assertFalse(audit['account_digests_match'])
        self.assertNotEqual(audit['feature_sha256'], audit['oracle_sha256'])
        with self.assertRaisesRegex(ValueError, 'audit failed'):
            self.w.apply([insert(8401, 1)])
        self.assertEqual(self.w.version, 1)

    def test_wal_contention_retries_bounded_and_stale_manifest_denied(self):
        self.assertEqual(self.w.db.execute("PRAGMA journal_mode").fetchone()[0], 'wal')
        self.assertEqual(self.w.db.execute("PRAGMA synchronous").fetchone()[0], 2)
        # Separate connection acquires writer lock then releases at 430ms; native timeout 250ms triggers at least one retry.
        lock = sqlite3.connect(self.path, check_same_thread=False, timeout=1)
        lock.execute("BEGIN IMMEDIATE")
        release = threading.Thread(target=lambda: (time.sleep(0.43), lock.commit()))
        release.start()
        try:
            r = self.w.apply([insert(8500, 0)], expected_parent=0)
            self.assertGreaterEqual(r['profile']['lock_retries'], 1)
            self.assertLess(r['profile']['lock_wait_ms'], 1800)
        finally:
            release.join()
            lock.close()
        # An old reviewed plan must not be retried against a newer head.
        with self.assertRaisesRegex(ValueError, 'stale parent'):
            self.w.apply([insert(8501, 0)], expected_parent=0)
        self.assertIsNone(self.w.get_event(8501))
        lock = sqlite3.connect(self.path, timeout=1)
        lock.execute("BEGIN IMMEDIATE")
        t = time.monotonic()
        try:
            with self.assertRaises(sqlite3.OperationalError):
                self.w.apply([insert(8502, 0)])
            self.assertLess(time.monotonic() - t, 2.5)
        finally:
            lock.rollback()
            lock.close()
        self.assertIsNone(self.w.get_event(8502))
        self.assertEqual(self.w.version, 1)

    def test_event_revision_immutable_except_one_way_interval_close(self):
        self.w.apply([insert(8600, 0)])
        with self.assertRaises(sqlite3.IntegrityError):
            self.w.db.execute("UPDATE event_revision SET amount_cents=9 WHERE event_id=8600")
        self.w.db.rollback()
        self.w.apply([dict(op='delete', id=8600)])
        with self.assertRaises(sqlite3.IntegrityError):
            self.w.db.execute("UPDATE event_revision SET valid_to=3 WHERE event_id=8600")
        self.w.db.rollback()
        self.assertIsNone(self.w.get_event(8600))
        self.assertEqual(
            self.w.db.execute(
                "SELECT op FROM changed_key WHERE version=2 AND event_id=8600"
            ).fetchone()[0],
            'delete',
        )

    def test_affected_mode_keeps_legacy_snapshot_hashes_available_and_audits_untouched(self):
        before = self.w.snapshot(0)
        r = self.w.apply([insert(8700, 0)], verify_mode="affected")
        self.assertEqual(r['verification_status'], 'AFFECTED_ACCOUNTS_VERIFIED_PENDING_FULL')
        self.assertIsNone(r['source_sha256'])
        self.assertIsNone(r['feature_sha256'])
        self.assertIsNone(r['equal'])
        self.assertEqual(r['digest_kind'], 'ACCOUNT_ROOT_V1')
        with self.assertRaises(sqlite3.IntegrityError):
            self.w.db.execute("UPDATE receipt_root SET source_root='tampered' WHERE version=1")
        self.w.db.rollback()
        self.assertEqual(self.w.snapshot(0), before)
        self.assertEqual(self.w.audit(1)['result'], 'PASS')
        self.assertEqual(self.w.features(1), self.w.oracle(1))
        # Untouched-account derived corruption is outside the synchronous check and must be detected later.
        self.w.db.execute(
            "UPDATE feature_revision SET daily_amount=daily_amount+1 WHERE account=4 AND day=0 AND valid_to IS NULL"
        )
        self.w.db.commit()
        r2 = self.w.apply([insert(8701, 0)], verify_mode='affected')
        self.assertEqual(r2['verification_status'], 'AFFECTED_ACCOUNTS_VERIFIED_PENDING_FULL')
        self.assertEqual(self.w.audit(2)['result'], 'FAIL')

    def test_affected_mode_rejects_touched_account_corruption(self):
        # Corruption on same account but outside the directly recomputed dirty range.
        self.w.db.execute(
            "UPDATE feature_revision SET daily_amount=daily_amount+1 WHERE account=3 AND day=89 AND valid_to IS NULL"
        )
        self.w.db.commit()
        with self.assertRaises(AssertionError):
            self.w.apply([insert(8800, 0)], verify_mode='affected')
        self.assertEqual(self.w.version, 0)
        self.assertIsNone(self.w.get_event(8800))


if __name__ == '__main__':
    unittest.main(verbosity=2)
