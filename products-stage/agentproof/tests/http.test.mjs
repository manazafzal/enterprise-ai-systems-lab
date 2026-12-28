import test from "node:test";
import assert from "node:assert/strict";
import { start } from "../server.mjs";
import { A, U, R, R2 } from "./fixture.mjs";
test("loopback browser entry and actual HTTP issue, 2 approvals, execute", async () => {
  const d = await start();
  try {
    const { url, fixture: f } = d;
    const page = await fetch(url);
    assert.equal(page.status, 200);
    assert.match(await page.text(), /AgentProof/);
    assert.equal((await fetch(url + "/ui.js")).status, 200);
    const call = async (op, who, body) => {
      const r = await fetch(url + "/agentproof/" + op, {
        method: "POST",
        headers: { authorization: "Bearer " + f.make(who), "content-type": "application/json" },
        body: JSON.stringify(body),
      });
      return [r.status, await r.json()];
    };
    const [s, v] = await call("issue", U, { tenant: A, nonce: crypto.randomUUID(), amountCents: 100 });
    assert.equal(s, 201);
    const b = {
      tenant: A,
      intentId: v.intent.context.intentId,
      dbIntentDigest: v.intent.context.dbIntentDigest,
      intentHash: v.intentHash,
    };
    assert.equal((await call("approve", R, b))[0], 200);
    assert.equal((await call("approve", R2, b))[0], 200);
    assert.equal((await call("execute", U, { ...b, idempotencyKey: crypto.randomUUID() }))[0], 200);
    console.log("PASS local HTTP UI and actual issue/approve/execute API integration");
  } finally {
    await d.close();
  }
});
