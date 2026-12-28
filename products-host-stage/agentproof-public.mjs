// Fixed public synthetic transaction; no user bearer token, no service key, no DB network.
const mode = process.argv[2] ?? "sqlite";
if (!["sqlite", "postgres"].includes(mode)) throw Error("bad fixture mode");
const { fixture, A, U, R, R2, F } =
  mode === "sqlite"
    ? await import("../products-stage/agentproof/sqlite-fixture.mjs")
    : await import("../products-stage/agentproof/tests/fixture.mjs");
import { verifyReceipt } from "../products-stage/agentproof/crypto.mjs";
import { canonical } from "../products-stage/agentproof/jcs.mjs";
const f = await fixture();
try {
  const issue = { tenant: A, nonce: crypto.randomUUID(), amountCents: 100 };
  const x = await f.request("issue", f.make(U), issue);
  if (x.status !== 201) throw Error("issue");
  const i = x.body.intent,
    b = {
      tenant: A,
      intentId: i.context.intentId,
      dbIntentDigest: i.context.dbIntentDigest,
      intentHash: x.body.intentHash,
    },
    k = crypto.randomUUID();
  const call = (op, who, args) => f.request(op, f.make(who), args);
  const denied = await call("execute", U, { ...b, idempotencyKey: k });
  const foreign = await call("approve", F, b);
  const a = await call("approve", R, b),
    a2 = await call("approve", R2, b);
  const r = await call("execute", U, { ...b, idempotencyKey: k }),
    dup = await call("execute", U, { ...b, idempotencyKey: k });
  if (
    denied.status !== 403 ||
    foreign.status !== 403 ||
    a.status !== 200 ||
    a2.status !== 200 ||
    r.status !== 200 ||
    dup.status !== 200
  )
    throw Error("flow");
  const z = r.body;
  await verifyReceipt(
    z.envelope,
    canonical(z.intent),
    canonical(z.artifact),
    {
      issuer: "agentproof:staging",
      audience: "agentproof:local-credit",
      tenant: A,
      kid: z.kid,
      now: Date.now(),
    },
    [f.keys.get(A).publicRecord],
  );
  if (JSON.stringify(z.artifact) !== JSON.stringify(dup.body.artifact)) throw Error("replay");
  const count = (
    await f.db.query(
      mode === "sqlite"
        ? "select count(*) n from effects"
        : "select count(*)::int n from controlplane.effects",
    )
  ).rows[0].n;
  if (count !== 1) throw Error("effect count");
  console.log(
    JSON.stringify({
      scope:
        "Guest fixture only. Local cryptographic test identity, " +
        (mode === "sqlite" ? "native durable SQLite" : "embedded PostgreSQL") +
        ". No actual Supabase Auth or payment.",
      mode,
      gates: {
        before_quorum: denied.status,
        foreign_tenant: foreign.status,
        approval_1: a.status,
        approval_2: a2.status,
        execute: r.status,
        same_key: dup.status,
        receipt_verified: true,
        effect_rows: count,
      },
      receipt: z.artifact,
      signed_envelope: z.envelope,
      fixture_public_pin: f.keys.get(A).publicRecord,
    }),
  );
} finally {
  await f.db.close();
}
