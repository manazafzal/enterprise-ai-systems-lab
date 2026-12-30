#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
root="$PWD"; out="${ATLAS_BROWSER_EVIDENCE_DIR:-$root/.atlas-browser-evidence}";mkdir -p "$out"
export PG_BIN_DIR="${PG_BIN_DIR:-/usr/lib/postgresql/17/bin}"
work="$(mktemp -d)"
trap '[[ -z "${pid:-}" ]] || kill "$pid" 2>/dev/null || true; "$PG_BIN_DIR/pg_ctl" -D "$work/data" -m immediate -w stop >/dev/null 2>&1 || true; rm -rf "$work"' EXIT
"$PG_BIN_DIR/initdb" -D "$work/data" -L "${PG_SHARE_DIR:-/usr/share/postgresql/17}" --locale=C.UTF-8 --encoding=UTF8 --auth=trust --username=atlas_fixture_admin >/dev/null
export ATLAS_PG_PORT="$(python -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1]);s.close()')"
"$PG_BIN_DIR/pg_ctl" -D "$work/data" -l "$work/postgres.log" -o "-k '' -h 127.0.0.1 -p $ATLAS_PG_PORT" -w start
psql=("$PG_BIN_DIR/psql" -X -h 127.0.0.1 -p "$ATLAS_PG_PORT" -U atlas_fixture_admin -v ON_ERROR_STOP=1)
"${psql[@]}" -d postgres -c 'CREATE DATABASE atlas_v3_fixture;' >/dev/null
"${psql[@]}" -d atlas_v3_fixture -c 'CREATE ROLE anon NOLOGIN; CREATE ROLE authenticated NOLOGIN; CREATE ROLE service_role NOLOGIN;' >/dev/null
"${psql[@]}" -d atlas_v3_fixture -f products-stage/incident-atlas/v3/backend/migration.sql >/dev/null
"${psql[@]}" -d atlas_v3_fixture -f products-stage/incident-atlas/v3/backend/seed.sql >/dev/null
node architecture/public-staging-v3/tests/atlas-local-bridge.mjs > "$work/bridge.log" 2>&1 & pid=$!
for i in {1..40};do if grep -qE '^[0-9]+$' "$work/bridge.log";then break;fi;sleep .1;done
port="$(grep -m1 -E '^[0-9]+$' "$work/bridge.log")"
python architecture/public-staging-v3/tests/atlas-browser.py "$port" "$out"
