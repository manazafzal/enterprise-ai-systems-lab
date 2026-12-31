"""Real loopback PostgreSQL: interrupted transaction, restart, backup/restore."""

import json
import os
from pathlib import Path
import subprocess
import time
import test_postgres as t
from test_model_and_checkpoint import checkpoint_state

WORK = Path(os.environ["CHRONOS_RECOVERY_DIR"]).resolve()
BIN = Path(os.environ["PG_BIN_DIR"]).resolve()


def cli(name, *args):
    return subprocess.run(
        [str(BIN / name), *args], capture_output=True, text=True, check=True, timeout=30
    )


def fingerprint():
    return checkpoint_state(2), t.query('baseline'), t.query('corrected')


def main():
    before = fingerprint()
    q = t.apply('aborted-recovery', 1, '2026-05-02T00:00:00Z', [t.rec('synthetic-killed')])
    # Stop the actual server with a transaction visibly open in an independent psql.
    with subprocess.Popen(
        [
            t.PSQL,
            '-X',
            '-h',
            '127.0.0.1',
            '-p',
            t.PORT,
            '-U',
            'chronos_owner',
            '-d',
            'postgres',
            '-v',
            'ON_ERROR_STOP=1',
            '-qAt',
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
    ) as worker:
        worker.stdin.write(
            "SET application_name='chronos-recovery-test'; BEGIN; "
            + q
            + " SELECT pg_sleep(30); COMMIT;\n"
        )
        worker.stdin.flush()
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if (
                t.run(
                    "SELECT count(*) FROM pg_stat_activity WHERE application_name='chronos-recovery-test' "
                    + "AND wait_event='PgSleep';"
                )
                == '1'
            ):
                break
            time.sleep(0.05)
        else:
            worker.kill()
            raise AssertionError('worker did not enter open transaction')
        start = time.perf_counter()
        cli('pg_ctl', '-D', str(WORK / 'data'), '-m', 'immediate', '-w', 'stop')
        worker.wait(timeout=5)
        cli(
            'pg_ctl',
            '-D',
            str(WORK / 'data'),
            '-l',
            str(WORK / 'log'),
            '-o',
            f"-k '' -h 127.0.0.1 -p {t.PORT}",
            '-w',
            'start',
        )
        restart_ms = round((time.perf_counter() - start) * 1000, 3)
    assert fingerprint() == before and t.head() == 1
    assert (
        t.run(
            "SELECT count(*) FROM portfolio_v3_chronos.revision WHERE event_id='synthetic-killed';"
        )
        == '0'
    )
    assert (
        t.run(
            "SELECT count(*) FROM portfolio_v3_chronos.batch WHERE request_key='aborted-recovery';"
        )
        == '0'
    )
    assert json.loads(t.run(q))['version'] == 2
    assert json.loads(t.run(q))['status'] == 'IDEMPOTENT_REPLAY'
    assert json.loads(t.run('SELECT portfolio_v3_chronos.audit_head();'))['status'] == 'PASS'
    expected = checkpoint_state(2)
    backup = WORK / 'backup.dump'
    start = time.perf_counter()
    cli(
        'pg_dump',
        '-h',
        '127.0.0.1',
        '-p',
        t.PORT,
        '-U',
        'chronos_owner',
        '-d',
        'postgres',
        '-Fc',
        '-f',
        str(backup),
    )
    t.run('CREATE DATABASE recovery_restored;')
    cli(
        'pg_restore',
        '-h',
        '127.0.0.1',
        '-p',
        t.PORT,
        '-U',
        'chronos_owner',
        '-d',
        'recovery_restored',
        '--exit-on-error',
        str(backup),
    )
    restore_ms = round((time.perf_counter() - start) * 1000, 3)
    t.DB = 'recovery_restored'
    assert checkpoint_state(2) == expected and t.head() == 2
    assert json.loads(t.run('SELECT portfolio_v3_chronos.audit_head();'))['status'] == 'PASS'
    print(
        json.dumps(
            {
                'db': t.run('SELECT version();'),
                'open_transaction_crash_recovery': 'PASS',
                'restart_ms': restart_ms,
                'lost_committed_rows': 0,
                'retry': 'IDEMPOTENT_REPLAY',
                'backup_bytes': backup.stat().st_size,
                'backup_restore_ms': restore_ms,
                'restored_head': t.head(),
                'checkpoint_comparison': 'PASS',
                'restore_audit': 'PASS',
                'scope': 'Disposable loopback PostgreSQL fixture; one observed restart and restore, not SLA.',
            }
        )
    )


if __name__ == '__main__':
    main()
