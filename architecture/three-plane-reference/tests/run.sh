#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bin="${PG_BIN_DIR:-/tmp/gateway-pg-binaries/root/usr/lib/postgresql/17/bin}"
share="${PG_SHARE_DIR:-/tmp/gateway-pg-binaries/root/usr/share/postgresql/17}"
tmp="$(mktemp -d /tmp/plane-db.XXXXXX)"
port="$(python - <<'PY'
import socket
with socket.socket() as s:
 s.bind(('127.0.0.1',0));print(s.getsockname()[1])
PY
)"
trap '"$bin/pg_ctl" -D "$tmp/data" -m fast -w stop >/dev/null 2>&1 || true; rm -rf "$tmp"' EXIT
"$bin/initdb" -D "$tmp/data" -L "$share" --locale=C.UTF-8 --encoding=UTF8 --auth=trust --username=plane_admin >/dev/null
"$bin/pg_ctl" -D "$tmp/data" -l "$tmp/log" -o "-h 127.0.0.1 -p $port -k ''" -w start >/dev/null
psql=("$bin/psql" -X -h 127.0.0.1 -p "$port" -U plane_admin -v ON_ERROR_STOP=1 -d postgres)
"${psql[@]}" -c 'CREATE ROLE control_publisher LOGIN; CREATE ROLE execution_operator LOGIN; CREATE ROLE audit_consumer LOGIN; CREATE ROLE shadow_ro LOGIN; CREATE ROLE shadow_writer LOGIN; ALTER ROLE shadow_ro SET default_transaction_read_only=on; CREATE ROLE fixture_actor_a LOGIN; CREATE ROLE fixture_actor_b LOGIN; CREATE ROLE fixture_actor_other_tenant LOGIN;' >/dev/null
"${psql[@]}" -f db/001.sql >/dev/null
"${psql[@]}" -f db/002_reservations.sql >/dev/null
PGPORT="$port" node --test tests/*.test.mjs
