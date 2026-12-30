#!/usr/bin/env bash
# Creates a temporary owned localhost DB, removes it afterward, never hosted data.
set -euo pipefail
cd "$(dirname "$0")/.."
bin="${PG_BIN_DIR:+$PG_BIN_DIR/}"
work="$(mktemp -d)"
data="$work/data"
args=(); if [[ -n "${PG_SHARE_DIR:-}" ]]; then args=(-L "$PG_SHARE_DIR"); fi
cleanup() {
  if "${bin}pg_ctl" -D "$data" status >/dev/null 2>&1; then
    "${bin}pg_ctl" -D "$data" -m immediate -w stop >/dev/null || true
  fi
  rm -rf "$work"
}
trap cleanup EXIT
"${bin}initdb" -D "$data" "${args[@]}" --locale=C.UTF-8 --encoding=UTF8 --auth=trust --username=atlas_fixture_admin >/dev/null
port="$(python -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1]);s.close()')"
"${bin}pg_ctl" -D "$data" -l "$work/postgres.log" -o "-k '' -h 127.0.0.1 -p $port" -w start
psql=("${bin}psql" -X -h 127.0.0.1 -p "$port" -U atlas_fixture_admin -v ON_ERROR_STOP=1)
"${psql[@]}" -d postgres -c 'CREATE DATABASE atlas_v3_fixture;' >/dev/null
"${psql[@]}" -d atlas_v3_fixture -c 'CREATE ROLE anon NOLOGIN; CREATE ROLE authenticated NOLOGIN; CREATE ROLE service_role NOLOGIN;' >/dev/null
"${psql[@]}" -d atlas_v3_fixture -f backend/migration.sql >/dev/null
"${psql[@]}" -d atlas_v3_fixture -f backend/seed.sql >/dev/null
ATLAS_TEST_DSN="host=127.0.0.1 port=$port dbname=atlas_v3_fixture user=atlas_fixture_admin" python tests/test_postgres.py
