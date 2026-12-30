#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BIN=${PG_BIN_DIR:-/tmp/gateway-pg-binaries/root/usr/lib/postgresql/17/bin}
SHARE=${PG_SHARE_DIR:-/tmp/gateway-pg-binaries/root/usr/share/postgresql/17}
work=$(mktemp -d /tmp/chronos-model-XXXXXX)
port=$(python -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1]);s.close()')
cleanup(){ "$BIN/pg_ctl" -D "$work/data" -m immediate -w stop >/dev/null 2>&1 || true; rm -rf "$work"; }
trap cleanup EXIT
"$BIN/initdb" -D "$work/data" -L "$SHARE" --locale=C.UTF-8 --encoding=UTF8 --auth=trust --username=chronos_owner >/dev/null
"$BIN/pg_ctl" -D "$work/data" -l "$work/log" -o "-k '' -h 127.0.0.1 -p $port" -w start >/dev/null
psql="$BIN/psql"
"$psql" -X -h 127.0.0.1 -p "$port" -U chronos_owner -d postgres -v ON_ERROR_STOP=1 -q -c 'CREATE ROLE anon NOLOGIN; CREATE ROLE authenticated NOLOGIN; CREATE ROLE service_role NOLOGIN;'
"$psql" -X -h 127.0.0.1 -p "$port" -U chronos_owner -d postgres -v ON_ERROR_STOP=1 -q -c 'CREATE DATABASE chronos_restored_older;'
"$psql" -X -h 127.0.0.1 -p "$port" -U chronos_owner -d postgres -v ON_ERROR_STOP=1 -q -f migration.sql >/dev/null
# A separate baseline-only restored snapshot, not a mutation of the corrected DB.
"$psql" -X -h 127.0.0.1 -p "$port" -U chronos_owner -d chronos_restored_older -v ON_ERROR_STOP=1 -q -f schema.sql >/dev/null
sed '/SELECT portfolio_v3_chronos.apply_batch/,$d' seed.sql | "$psql" -X -h 127.0.0.1 -p "$port" -U chronos_owner -d chronos_restored_older -v ON_ERROR_STOP=1 -q >/dev/null
PYTHONDONTWRITEBYTECODE=1 PSQL="$psql" PGPORT="$port" PGOLDERDB=chronos_restored_older python test_model_and_checkpoint.py "$@"
