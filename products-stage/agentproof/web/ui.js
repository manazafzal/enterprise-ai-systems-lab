let binding, key;
const el = (id) => document.getElementById(id);
async function api(op, token, body) {
  try {
    const r = await fetch("/agentproof/" + op, {
        method: "POST",
        headers: { authorization: "Bearer " + token, "content-type": "application/json" },
        body: JSON.stringify(body),
      }),
      v = await r.json();
    el("output").textContent = JSON.stringify({ status: r.status, ...v }, null, 2);
    return r.ok ? v : null;
  } catch {
    el("output").textContent = "Transport unavailable; do not repeat under a different key.";
    return null;
  }
}
el("issue").onclick = async () => {
  const v = await api("issue", el("operator").value, {
    tenant: el("tenant").value,
    nonce: crypto.randomUUID(),
    amountCents: Number(el("amount").value),
  });
  if (v) {
    binding = {
      tenant: v.intent.tenant,
      intentId: v.intent.context.intentId,
      dbIntentDigest: v.intent.context.dbIntentDigest,
      intentHash: v.intentHash,
    };
    key = crypto.randomUUID();
  }
};
el("approve").onclick = () =>
  binding ? api("approve", el("reviewer").value, binding) : (el("output").textContent = "Issue first.");
el("execute").onclick = () =>
  binding
    ? api("execute", el("operator").value, { ...binding, idempotencyKey: key })
    : (el("output").textContent = "Issue first.");
