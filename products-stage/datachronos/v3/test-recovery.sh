#!/usr/bin/env bash
# Local disposable test only. No external database URL is accepted.
set -euo pipefail
cd "$(dirname "$0")"
BIN=${PG_BIN_DIR:?Set PG_BIN_DIR to local PostgreSQL binaries}
SHARE=${PG_SHARE_DIR:?Set PG_SHARE_DIR to local PostgreSQL share}
work=$(mktemp -d /tmp/chronos-recovery-XXXXXX)
port=$(python -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1]);s.close()')
cleanup(){ "$BIN/pg_ctl" -D "$work/data" -m immediate -w stop >/dev/null 2>&1 || true; rm -rf "$work"; }
trap cleanup EXIT
"$BIN/initdb" -D "$work/data" -L "$SHARE" --locale=C.UTF-8 --encoding=UTF8 --auth=trust --username=chronos_owner >/dev/null
"$BIN/pg_ctl" -D "$work/data" -l "$work/log" -o "-k '' -h 127.0.0.1 -p $port" -w start >/dev/null
export PSQL="$BIN/psql" PGPORT="$port" PG_BIN_DIR="$BIN" CHRONOS_RECOVERY_DIR="$work"
"$PSQL" -X -h 127.0.0.1 -p "$port" -U chronos_owner -d postgres -v ON_ERROR_STOP=1 -q -c 'CREATE ROLE anon NOLOGIN; CREATE ROLE authenticated NOLOGIN; CREATE ROLE service_role NOLOGIN;'
"$PSQL" -X -h 127.0.0.1 -p "$port" -U chronos_owner -d postgres -v ON_ERROR_STOP=1 -q -f migration.sql >/dev/null
PYTHONDONTWRITEBYTECODE=1 python test_recovery.py
