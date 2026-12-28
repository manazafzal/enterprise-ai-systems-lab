import test from "node:test";
import assert from "node:assert/strict";
import { fixture, A, B, U, R, R2, F } from "./fixture.mjs";
import { verifyReceipt } from "../crypto.mjs";
import { canonical } from "../jcs.mjs";
const nonce = "20000000-0000-0000-0000-000000000001",
  key = "30000000-0000-0000-0000-000000000001";
test("AgentProof working API with verified local cryptographic token and actual PostgreSQL transaction", async () => {
  const f = await fixture();
  try {
    const issue = { tenant: A, nonce, amountCents: 100 };
    const t = f.make(U);
    const q = (op, t, b) => f.request(op, t, b);
    assert.equal((await q("issue", f.make(U, { exp: 1 }), issue)).status, 401);
    assert.equal((await q("issue", f.make(U, { iss: "https://wrong.invalid" }), issue)).status, 401);
    const forged = t.slice(0, t.lastIndexOf(".") + 1) + "AA";
    assert.equal((await q("issue", forged, issue)).status, 401);
    assert.equal((await q("issue", t, { ...issue, subject: U })).status, 400);
    assert.equal(
      (
        await q(
          "issue",
          t,
          '{"tenant":"' + A + '","tenant":"' + B + '","nonce":"' + nonce + '","amountCents":100}',
        )
      ).status,
      400,
    );
    assert.equal((await q("issue", t, { ...issue, amountCents: 1.25 })).status, 400);
    assert.equal((await q("issue", f.make(F), issue)).status, 403);
    const created = await q("issue", t, issue);
    assert.equal(created.status, 201, JSON.stringify(created));
    console.log("PASS issued exact dual binding");
    const i = created.body.intent,
      base = {
        tenant: A,
        intentId: i.context.intentId,
        dbIntentDigest: i.context.dbIntentDigest,
        intentHash: created.body.intentHash,
      };
    assert.equal((await q("execute", t, { ...base, idempotencyKey: key })).status, 403);
    assert.equal((await q("approve", t, base)).status, 403);
    assert.equal((await q("approve", f.make(R), { ...base, intentHash: "f".repeat(64) })).status, 409);
    assert.equal((await q("approve", f.make(R), base)).status, 200);
    assert.equal((await q("execute", t, { ...base, idempotencyKey: key })).status, 403);
    assert.equal((await q("approve", f.make(R2), base)).status, 200);
    const run = await q("execute", t, { ...base, idempotencyKey: key });
    assert.equal(run.status, 200, JSON.stringify(run));
    const b = run.body;
    await verifyReceipt(
      b.envelope,
      canonical(b.intent),
      canonical(b.artifact),
      {
        issuer: "agentproof:staging",
        audience: "agentproof:local-credit",
        tenant: A,
        kid: b.kid,
        now: Date.now(),
      },
      [f.keys.get(A).publicRecord],
    );
    const dup = await q("execute", t, { ...base, idempotencyKey: key });
    assert.equal(dup.status, 200);
    assert.deepEqual(dup.body.artifact, b.artifact);
    assert.equal(
      (await q("execute", t, { ...base, idempotencyKey: "30000000-0000-0000-0000-000000000002" })).status,
      409,
    );
    assert.equal((await q("execute", f.make(F), { ...base, idempotencyKey: key })).status, 403);
    const counts = (await f.db.query("SELECT count(*)::int AS n FROM controlplane.effects")).rows[0];
    assert.equal(counts.n, 1);
    await assert.rejects(
      verifyReceipt(
        b.envelope,
        canonical(b.intent),
        canonical({ ...b.artifact, amountCents: 101 }),
        {
          issuer: "agentproof:staging",
          audience: "agentproof:local-credit",
          tenant: A,
          kid: b.kid,
          now: Date.now(),
        },
        [f.keys.get(A).publicRecord],
      ),
    );
    console.log(
      "PASS forged/expired/foreign token, strict schema, 2 reviewers, same-key " +
        "replay, different-key conflict, signed artifact tampering",
    );
  } finally {
    await f.db.close();
  }
});
