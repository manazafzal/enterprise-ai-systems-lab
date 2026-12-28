import { canonical, strictIntentParse } from "./jcs.mjs";
import { intentDigest, sha, hex, signFixture, verifyReceipt } from "./crypto.mjs";
import { compile, evaluate, json } from "./policy.mjs";
const dec = new TextDecoder("utf-8", { fatal: true }),
  enc = new TextEncoder();
const audience = "agentproof:local-credit",
  issuer = "agentproof:staging";
const uuid = (s) =>
  typeof s === "string" && /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/.test(s);
const digest = (s) => typeof s === "string" && /^[a-f0-9]{64}$/.test(s);
const fail = (status, code) => {
  throw Object.assign(new Error(code), { status, code });
};
const exact = (o, keys) =>
  o &&
  typeof o === "object" &&
  !Array.isArray(o) &&
  Object.keys(o).length === keys.length &&
  keys.every((k) => Object.hasOwn(o, k));
const bytesHash = (v) => hex(new Uint8Array(v));
const dbHash = (v) =>
  typeof v === "string" && v.startsWith("\\x") ? v.slice(2) : v instanceof Uint8Array ? bytesHash(v) : v;
function check(s) {
  if (!uuid(s)) fail(400, "INVALID_ID");
  return s;
}
function hash(s) {
  if (!digest(s)) fail(400, "INVALID_DIGEST");
  return s;
}
const scopeRule = (t, u, a) => {
  const p = compile(
    json({
      schema: "controlplane-policy/v1",
      policy: "agentproof-scope",
      version: 1,
      tenant: t,
      rules: [
        {
          id: "mock-credit",
          when: {
            op: "all",
            args: [
              { op: "eq", field: "action", value: "issue_credit" },
              { op: "eq", field: "target", value: "internal_erp" },
              { op: "lte", field: "amountCents", value: 50000 },
            ],
          },
          then: { decision: "ALLOW", obligations: ["audit", "reconcile_before_retry"] },
        },
      ],
    }),
  );
  const e = evaluate(
    p,
    json({
      tenant: t,
      resourceTenant: t,
      principal: u,
      group: "finance_operator",
      action: "issue_credit",
      target: "internal_erp",
      resource: "local-credit",
      amountCents: a,
      classification: "internal",
      provenance: "trusted",
      currency: "AUD",
    }),
  );
  if (e.decision !== "ALLOW") fail(403, "SCOPE_DENIED");
  return e.policyHash;
};
function binding(row, encoding) {
  const expiry = Date.parse(row.expires_at);
  if (!Number.isSafeInteger(expiry)) fail(502, "BAD_DB_RESPONSE");
  const amount = Number(row.amount_cents),
    epoch = Number(row.actor_epoch),
    version = Number(row.policy_version);
  if (
    !Number.isSafeInteger(amount) ||
    amount < 1 ||
    amount > 50000 ||
    !Number.isSafeInteger(epoch) ||
    epoch < 1 ||
    !Number.isSafeInteger(version) ||
    version < 1 ||
    row.destination !== "local:sandbox:credit"
  )
    fail(502, "BAD_DB_RESPONSE");
  const t = check(row.tenant),
    u = check(row.actor);
  return {
    version: 1,
    tenant: t,
    subject: u,
    audience,
    action: "issue_credit",
    destination: row.destination,
    arguments: { amountCents: amount },
    policyHash: hash(dbHash(row.policy_digest)),
    expiry,
    nonce: check(row.nonce),
    obligations: ["audit", "review-as-db-policy", "reconcile-before-retry"],
    context: {
      dbIntentDigest: hash(dbHash(row.digest)),
      intentId: check(row.id),
      actorEpoch: epoch,
      dbPolicyVersion: version,
      gatewayPolicyHash: scopeRule(t, u, amount),
      encoding,
    },
  };
}
async function requestBody(req) {
  if (req.headers.get("content-type")?.split(";")[0] !== "application/json") fail(415, "CONTENT_TYPE");
  const reader = req.body?.getReader();
  if (!reader) fail(400, "BODY_REQUIRED");
  let chunks = [],
    n = 0;
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      if ((n += value.length) > 8192) {
        await reader.cancel();
        fail(413, "BODY_LIMIT");
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  const bytes = new Uint8Array(n);
  let off = 0;
  for (const c of chunks) {
    bytes.set(c, off);
    off += c.length;
  }
  try {
    return strictIntentParse(bytes);
  } catch {
    fail(400, "INVALID_JSON");
  }
}
function tokenClaims(token) {
  try {
    const s = token.split(".");
    if (s.length !== 3 || s.some((x) => !x || !/^[A-Za-z0-9_-]+$/.test(x))) throw Error();
    return JSON.parse(atob(s[1].replaceAll("-", "+").replaceAll("_", "/")));
  } catch {
    fail(401, "AUTH_REQUIRED");
  }
}
export function makeSupabaseTransport({
  url,
  publishableKey,
  serviceKey,
  fetcher = fetch,
  clock = () => Date.now(),
}) {
  if (!/^https:\/\/[a-z0-9]+\.supabase\.co$/.test(url) || !publishableKey || !serviceKey)
    throw Error("SERVER_CONFIG_MISSING");
  return {
    async authenticate(token) {
      const claims = tokenClaims(token);
      let r;
      try {
        r = await fetcher(url + "/auth/v1/user", {
          headers: { apikey: publishableKey, Authorization: "Bearer " + token },
          signal: AbortSignal.timeout(5000),
        });
      } catch {
        fail(503, "AUTH_UNAVAILABLE");
      }
      if (!r.ok) fail(r.status >= 500 ? 503 : 401, r.status >= 500 ? "AUTH_UNAVAILABLE" : "AUTH_REQUIRED");
      const user = await r.json();
      const aud = Array.isArray(claims.aud) ? claims.aud : [claims.aud];
      if (
        claims.iss !== url + "/auth/v1" ||
        !aud.includes("authenticated") ||
        claims.role !== "authenticated" ||
        !uuid(user.id) ||
        user.id !== claims.sub ||
        !Number.isSafeInteger(claims.exp) ||
        clock() >= claims.exp * 1000 ||
        (claims.nbf !== undefined && (!Number.isSafeInteger(claims.nbf) || clock() < claims.nbf * 1000))
      )
        fail(401, "AUTH_REQUIRED");
      return user.id;
    },
    async rpc(op, args) {
      if (!["issue", "intent", "approve", "execute"].includes(op)) fail(500, "INTERNAL");
      let r;
      try {
        r = await fetcher(url + "/rest/v1/rpc/agentproof_" + op, {
          method: "POST",
          headers: {
            apikey: serviceKey,
            Authorization: "Bearer " + serviceKey,
            "content-type": "application/json",
          },
          body: JSON.stringify(args),
          signal: AbortSignal.timeout(8000),
        });
      } catch {
        fail(503, "STATE_UNKNOWN_RETRY_SAME_KEY");
      }
      if (!r.ok) {
        let c;
        try {
          c = (await r.json()).code;
        } catch {}
        if (c === "42501") fail(403, "DENIED");
        if (c === "23505") fail(409, "CONFLICT");
        if (c === "22023") fail(400, "INVALID_REQUEST");
        fail(503, "STATE_UNKNOWN_RETRY_SAME_KEY");
      }
      const raw = await r.text();
      if (!raw) return null;
      const result = JSON.parse(raw);
      return Array.isArray(result) ? result[0] : result;
    },
  };
}
// signingKey(tenant) must return a trusted, pinned tenant-specific key; local fixture only.
// No gateway deployment until authorized secret custody and real getUser test.
export function gateway({
  transport,
  signingKey,
  now = () => Date.now(),
  encoding = "postgres-jsonb-array-v1",
}) {
  if (!["postgres-jsonb-array-v1", "sqlite-json-array-v1"].includes(encoding))
    throw Error("INVALID_ENCODING_PROFILE");
  const response = (o, status = 200) =>
    new Response(JSON.stringify(o), {
      status,
      headers: {
        "content-type": "application/json",
        "cache-control": "no-store",
        "x-content-type-options": "nosniff",
      },
    });
  return async (req) => {
    try {
      if (req.method !== "POST") fail(405, "METHOD");
      const m = /\/(issue|approve|execute)$/.exec(new URL(req.url).pathname);
      if (!m) fail(404, "NOT_FOUND");
      const auth = /^Bearer ([A-Za-z0-9._-]{1,4096})$/.exec(req.headers.get("authorization") ?? "");
      if (!auth) fail(401, "AUTH_REQUIRED");
      const subject = await transport.authenticate(auth[1]);
      if (!uuid(subject)) fail(401, "AUTH_REQUIRED");
      const b = await requestBody(req),
        op = m[1];
      if (op === "issue") {
        if (
          !exact(b, ["tenant", "nonce", "amountCents"]) ||
          !Number.isSafeInteger(b.amountCents) ||
          b.amountCents < 1 ||
          b.amountCents > 50000
        )
          fail(400, "INVALID_REQUEST");
        const t = check(b.tenant),
          n = check(b.nonce);
        scopeRule(t, subject, b.amountCents);
        const row = await transport.rpc("issue", {
          t,
          subject0: subject,
          n,
          a: b.amountCents,
          d: "local:sandbox:credit",
        });
        const raw = binding(row, encoding);
        if (
          raw.tenant !== t ||
          raw.subject !== subject ||
          raw.nonce !== n ||
          raw.arguments.amountCents !== b.amountCents
        )
          fail(502, "BAD_DB_RESPONSE");
        return response(
          { state: "PENDING_REVIEW", intent: raw, intentHash: await intentDigest(canonical(raw)) },
          201,
        );
      }
      if (
        !exact(
          b,
          op === "approve"
            ? ["tenant", "intentId", "dbIntentDigest", "intentHash"]
            : ["tenant", "intentId", "dbIntentDigest", "intentHash", "idempotencyKey"],
        )
      )
        fail(400, "INVALID_REQUEST");
      const t = check(b.tenant),
        i = check(b.intentId),
        h = hash(b.dbIntentDigest),
        jh = hash(b.intentHash);
      const row = await transport.rpc("intent", { t, subject0: subject, i });
      const raw = binding(row, encoding);
      const canonicalIntent = canonical(raw);
      if (
        raw.tenant !== t ||
        raw.context.intentId !== i ||
        raw.context.dbIntentDigest !== h ||
        (await intentDigest(canonicalIntent)) !== jh
      )
        fail(409, "BINDING_MISMATCH");
      if (op === "approve") {
        await transport.rpc("approve", { t, subject0: subject, i, h: "\\x" + h });
        return response({ state: "APPROVAL_RECORDED", intentHash: jh });
      }
      if (raw.subject !== subject) fail(403, "DENIED");
      const k = check(b.idempotencyKey);
      const key = await signingKey(t);
      if (!key) fail(503, "SIGNER_UNAVAILABLE");
      const r = await transport.rpc("execute", { t, subject0: subject, i, h: "\\x" + h, k });
      if (
        r.tenant !== t ||
        r.intent !== i ||
        dbHash(r.digest) !== h ||
        r.actor !== subject ||
        Number(r.amount_cents) !== raw.arguments.amountCents
      )
        fail(503, "STATE_UNKNOWN_RETRY_SAME_KEY");
      const artifact = {
        tenant: t,
        intentId: i,
        subject,
        dbIntentDigest: h,
        intentHash: jh,
        dbReceiptHash: hash(dbHash(r.receipt_hash)),
        prevHash: hash(dbHash(r.prev_hash)),
        seq: Number(r.seq),
        amountCents: Number(r.amount_cents),
        committedAt: new Date(r.committed_at).toISOString(),
        encoding,
      };
      if (!Number.isSafeInteger(artifact.seq) || artifact.seq < 1) fail(503, "STATE_UNKNOWN_RETRY_SAME_KEY");
      const issuedAt = now();
      const claims = {
        version: 1,
        kind: "receipt",
        issuer,
        audience,
        tenant: t,
        kid: key.publicRecord.kid,
        issuedAt,
        expiresAt: issuedAt + 600000,
        intentHash: jh,
        receiptId: i,
        outcome: "COMMITTED",
        artifactHash: hex(await sha(canonical(artifact))),
      };
      let envelope;
      try {
        envelope = await signFixture(claims, key);
        await verifyReceipt(
          envelope,
          canonicalIntent,
          canonical(artifact),
          { kind: "receipt", issuer, audience, tenant: t, kid: key.publicRecord.kid, now: issuedAt },
          [key.publicRecord],
        );
      } catch {
        fail(503, "COMMITTED_EVIDENCE_PENDING_RETRY_SAME_KEY");
      }
      return response({
        state: "COMMITTED_LOCAL_EFFECT",
        artifact,
        intent: raw,
        envelope,
        kid: key.publicRecord.kid,
      });
    } catch (e) {
      return response({ error: e.code ?? "INTERNAL" }, e.status ?? 500);
    }
  };
}
