#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
BIN=${PG_BIN_DIR:?Set PG_BIN_DIR to a local PostgreSQL installation}
SHARE=${PG_SHARE_DIR:?Set PG_SHARE_DIR to its share directory}
PYTHON=${PYTHON_BIN:-python}
work=$(mktemp -d /tmp/chronos-scenarios-XXXXXX)
port=$("$PYTHON" -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1]);s.close()')
cleanup(){ "$BIN/pg_ctl" -D "$work/data" -m immediate -w stop >/dev/null 2>&1 || true; rm -rf "$work"; }
trap cleanup EXIT
"$BIN/initdb" -D "$work/data" -L "$SHARE" --locale=C.UTF-8 --encoding=UTF8 --auth=trust --username=chronos_owner >/dev/null
"$BIN/pg_ctl" -D "$work/data" -l "$work/log" -o "-k '' -h 127.0.0.1 -p $port" -w start >/dev/null
"$BIN/psql" -X -h 127.0.0.1 -p "$port" -U chronos_owner -d postgres -v ON_ERROR_STOP=1 -q -c 'CREATE ROLE anon NOLOGIN; CREATE ROLE authenticated NOLOGIN; CREATE ROLE service_role NOLOGIN;'
"$BIN/psql" -X -h 127.0.0.1 -p "$port" -U chronos_owner -d postgres -v ON_ERROR_STOP=1 -q -f migration.sql >/dev/null
CHRONOS_CAMPAIGN_DISPOSABLE=yes PGPORT="$port" PYTHONDONTWRITEBYTECODE=1 "$PYTHON" test_scenario_campaign.py "$@"
