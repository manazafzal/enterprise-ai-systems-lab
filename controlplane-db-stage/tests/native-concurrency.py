"""Run ONLY on the fresh disposable native cluster created by run-native.sh."""

import os, subprocess, concurrent.futures


def sql(s, check=True):
    p = subprocess.run(
        ["psql", "-X", "-qAt", "-v", "ON_ERROR_STOP=1", "-c", s],
        env=os.environ,
        capture_output=True,
        text=True,
    )
    if check and p.returncode:
        raise RuntimeError(p.stderr)
    return p


T = "00000000-0000-0000-0000-000000000001"
U = "10000000-0000-0000-0000-000000000001"
R = "10000000-0000-0000-0000-000000000003"
N = "20000000-0000-0000-0000-000000000004"
K = "30000000-0000-0000-0000-000000000004"


def role(u):
    return f"SET test.verified_subject='{u}'; SET ROLE authenticated;"


issue = sql(
    role(U)
    + f"SELECT id||'|'||encode(digest,'hex') FROM controlplane.issue('{T}','{N}',400,'local:sandbox:credit');"
).stdout.strip()
i, h = issue.split("|")
sql(role(R) + f"SELECT controlplane.approve('{T}','{i}',decode('{h}','hex'));")


def execute(_):
    return sql(
        role(U)
        + "SELECT encode(receipt_hash,'hex') FROM"
        f" controlplane.execute_mock('{T}','{i}',decode('{h}','hex'),'{K}');"
    ).stdout.strip()


with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    rows = list(pool.map(execute, range(16)))
assert len(set(rows)) == 1 and len(rows[0]) == 64, rows
counts = sql(
    f"SELECT (SELECT count(*) FROM controlplane.effects WHERE intent='{i}')||'|'||(SELECT count(*) FROM"
    f" controlplane.receipts WHERE intent='{i}')||'|'||(SELECT count(*) FROM controlplane.replays WHERE"
    f" intent='{i}');"
).stdout.strip()
assert counts == "1|1|1", counts
d = sql(
    role(U)
    + "SELECT"
    f" controlplane.execute_mock('{T}','{i}',decode('{h}','hex'),'30000000-0000-0000-0000-000000000005');",
    check=False,
)
assert d.returncode and "already committed" in d.stderr, d
print(
    "PASS concurrent 16 repeated calls -> one identical receipt; one effect, one receipt, one replay;"
    " different key rejected"
)
