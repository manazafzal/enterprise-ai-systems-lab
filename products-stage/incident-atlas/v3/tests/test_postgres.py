"""Real disposable PostgreSQL privilege, replay, row and rollback assertions."""

import os, json, psycopg

DSN = os.environ['ATLAS_TEST_DSN']
assert 'host=127.0.0.1' in DSN and 'dbname=atlas_v3_fixture' in DSN


def main():
    with psycopg.connect(DSN, autocommit=True) as db:
        print('DATABASE', db.execute('SELECT version()').fetchone()[0])
        db.execute('SET ROLE service_role')
        cases = [
            'gcp-2025-06-12',
            'gcp-2026-08-20',
            'masked-chain',
            'missing-span',
            'unstable-repeat',
            'healthy-complete',
            'budget-review',
            'order-sensitive',
        ]
        for case in cases:
            data = db.execute('SELECT public.portfolio_v3_atlas_demo(%s)', (case,)).fetchone()[0]
            assert (
                data['incident']['case'] == case
                and data['health']['all_replay_checks_pass'] is True
            )
            assert data['health']['database_read'] is True
            assert data['health']['audit_count'] == (8 if case.startswith('gcp') else 1)
            print(
                case,
                'OBS',
                data['health']['observation_count'],
                'AUDITS',
                data['health']['audit_count'],
                'REPLAY',
                data['health']['all_replay_checks_pass'],
            )
            if case == 'masked-chain':
                assert data['audit_outcomes'][0]['result']['one_minimal'] == ['s02', 's04', 's14']
                assert data['replay_checks'][0]['execution_count'] == 84
            if case == 'order-sensitive':
                assert data['audit_outcomes'][0]['result']['ordered_sequence'] == [
                    's02',
                    's04',
                    's14',
                ]
                assert data['audit_outcomes'][0]['result']['strict_superset_state'] == 'FAILURE'
        for invalid in ('not-a-case', None, 'masked-chain/extra'):
            try:
                db.execute('SELECT public.portfolio_v3_atlas_demo(%s)', (invalid,))
                raise AssertionError('accepted unknown fixture')
            except psycopg.errors.InvalidParameterValue:
                pass
        try:
            db.execute('SELECT * FROM portfolio_v3_atlas.incidents')
            raise AssertionError('direct read allowed')
        except psycopg.errors.InsufficientPrivilege:
            pass
        db.execute('RESET ROLE')
        for role in ('anon', 'authenticated'):
            db.execute('SET ROLE ' + role)
            try:
                db.execute("SELECT public.portfolio_v3_atlas_demo('masked-chain')")
                raise AssertionError('client RPC allowed')
            except psycopg.errors.InsufficientPrivilege:
                pass
            finally:
                db.execute('RESET ROLE')
        with db.transaction(force_rollback=True):
            db.execute(
                """INSERT INTO portfolio_v3_atlas.incidents
        (tenant_id,incident_id,version,title,source_kind,manifest_sha256)
        VALUES ('private-tenant','masked-chain',1,'private-marker','owned_local_otel_fixture',repeat('f',64))"""
            )
            db.execute(
                """INSERT INTO portfolio_v3_atlas.observations
        (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,details)
        VALUES ('private-tenant','masked-chain',1,'private-marker',now(),'OTEL_SPAN','private','{}')"""
            )
            db.execute('SET LOCAL ROLE service_role')
            data = db.execute("SELECT public.portfolio_v3_atlas_demo('masked-chain')").fetchone()[0]
            assert 'private-marker' not in json.dumps(data)
        assert (
            db.execute(
                "SELECT count(*) FROM portfolio_v3_atlas.incidents WHERE tenant_id='private-tenant'"
            ).fetchone()[0]
            == 0
        )
        try:
            db.execute(
                """INSERT INTO portfolio_v3_atlas.observations
       (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,details)
       VALUES ('wrong-tenant','masked-chain',1,'bad',now(),'OTEL_SPAN','private','{}')"""
            )
            raise AssertionError('cross-tenant FK allowed')
        except psycopg.errors.ForeignKeyViolation:
            pass
        try:
            db.execute(
                "UPDATE portfolio_v3_atlas.incidents SET title='mutated' WHERE incident_id='masked-chain'"
            )
            raise AssertionError('immutable row updated')
        except psycopg.errors.RaiseException:
            pass
        assert db.execute("SELECT count(*) FROM portfolio_v3_atlas.incidents").fetchone()[0] == 8
        print(
            'PASS real PostgreSQL replay, malformed case, service-only RPC, private schema, tenant isolation, rollback, composite FK, immutable row'
        )


if __name__ == '__main__':
    main()
