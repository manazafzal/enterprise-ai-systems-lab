#!/bin/sh
set -eu
# Requires fresh, locally installed PostgreSQL 17 tools, no existing database.
# Never accepts a target DSN; private Unix socket and no TCP listener.
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
D=$(mktemp -d)
export PGHOST="$D" PGPORT=55437 PGDATABASE=postgres PGUSER="$(id -un)"
unset PGSERVICE PGSERVICEFILE PGPASSWORD PGOPTIONS
cleanup(){ pg_ctl -D "$D/data" stop -m fast >/dev/null 2>&1 || true; rm -rf "$D"; }
trap cleanup EXIT INT TERM
initdb -D "$D/data" --no-locale --encoding=UTF8 --auth-local=trust --auth-host=reject
pg_ctl -D "$D/data" -l "$D/server.log" -o "-k $D -p $PGPORT -c listen_addresses='' -c unix_socket_permissions=0700" start
psql -X -At -v ON_ERROR_STOP=1 -c "SELECT version()"
v=$(psql -X -At -v ON_ERROR_STOP=1 -c "SELECT current_setting('server_version_num')::integer/10000")
[ "$v" = 17 ]
psql -X -v ON_ERROR_STOP=1 -f "$ROOT/tests/bootstrap-test-auth.sql"
for f in "$ROOT"/migrations/*.sql; do psql -X -v ON_ERROR_STOP=1 -f "$f"; done
psql -X -v ON_ERROR_STOP=1 -f "$ROOT/tests/invariants.sql"
python3 "$ROOT/tests/native-concurrency.py"
