import { canonical, strictIntentParse, scalar, LIMITS } from "./jcs.mjs";
const enc = new TextEncoder(),
  sub = globalThis.crypto.subtle;
const fail = (r) => {
  throw new Error(r);
};
const concat = (...parts) => {
  let out = new Uint8Array(parts.reduce((s, x) => s + x.length, 0)),
    p = 0;
  for (const x of parts) {
    out.set(x, p);
    p += x.length;
  }
  return out;
};
export const bytesEqual = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
export const hex = (bytes) => Array.from(bytes, (x) => x.toString(16).padStart(2, "0")).join("");
export const fromHex = (s) => {
  if (typeof s !== "string" || !/^[a-f0-9]{64}$/.test(s)) fail("INVALID_HASH");
  return Uint8Array.from(s.match(/../g), (x) => parseInt(x, 16));
};
export const sha = async (bytes) => new Uint8Array(await sub.digest("SHA-256", bytes));
const b64 = (bytes) =>
  btoa(Array.from(bytes, (x) => String.fromCharCode(x)).join(""))
    .replaceAll("+", "-")
    .replaceAll("/", "_")
    .replace(/=+$/, "");
const unb64 = (s, max) => {
  if (typeof s !== "string" || s.length > Math.ceil((max * 4) / 3) || !/^[A-Za-z0-9_-]+$/.test(s))
    fail("INVALID_ENCODING");
  let x = Uint8Array.from(atob(s.replaceAll("-", "+").replaceAll("_", "/")), (c) => c.charCodeAt(0));
  if (x.length > max || b64(x) !== s) fail("INVALID_ENCODING");
  return x;
};
const fields = (obj, keys) => {
  if (
    !obj ||
    typeof obj !== "object" ||
    Array.isArray(obj) ||
    Object.keys(obj).length !== keys.length ||
    keys.some((k) => !Object.hasOwn(obj, k))
  )
    fail("INVALID_SCHEMA");
};
const id = (s) => {
  if (typeof s !== "string" || !/^[A-Za-z0-9._:-]{1,128}$/.test(s)) fail("INVALID_ID");
  return s;
};
const epoch = (n) => {
  if (!Number.isSafeInteger(n) || n < 0) fail("INVALID_TIME");
  return n;
};
const digest = (s) => {
  fromHex(s);
  return s;
};
export const intentKeys = [
  "version",
  "tenant",
  "subject",
  "audience",
  "action",
  "destination",
  "arguments",
  "policyHash",
  "expiry",
  "nonce",
  "obligations",
  "context",
];
export function validateIntent(intent) {
  fields(intent, intentKeys);
  if (intent.version !== 1) fail("INVALID_SCHEMA");
  for (const k of ["tenant", "subject", "audience", "action", "destination", "nonce"]) id(intent[k]);
  digest(intent.policyHash);
  epoch(intent.expiry);
  if (
    !intent.arguments ||
    typeof intent.arguments !== "object" ||
    Array.isArray(intent.arguments) ||
    !Array.isArray(intent.obligations) ||
    !intent.context ||
    typeof intent.context !== "object" ||
    Array.isArray(intent.context)
  )
    fail("INVALID_SCHEMA");
  // Explicit fixture scope: money is exact integer cents; reject ambiguous numbers anywhere in monetary fields.
  function money(x) {
    if (x && typeof x === "object")
      for (const [k, v] of Object.entries(x)) {
        if (
          /(?:amount|price|cost|total|fee)(?:Cents|_cents)$/i.test(k) &&
          (!Number.isSafeInteger(v) || v < 0)
        )
          fail("INVALID_MONEY");
        money(v);
      }
  }
  function exact(x) {
    if (typeof x === "number" && (!Number.isSafeInteger(x) || Object.is(x, -0)))
      fail("EXACT_INTEGER_REQUIRED");
    if (x && typeof x === "object") for (const v of Object.values(x)) exact(v);
  }
  exact(intent);
  money(intent.arguments);
  return intent;
}
export async function intentDigest(raw) {
  const parsed = validateIntent(strictIntentParse(raw));
  return hex(await sha(concat(enc.encode("intent/v1\0"), canonical(parsed))));
}
const kinds = ["decision", "receipt", "checkpoint"];
const common = ["version", "kind", "issuer", "audience", "tenant", "kid", "issuedAt", "expiresAt"];
const schemas = {
  decision: [...common, "intentHash", "nonce", "subject", "decision"],
  receipt: [...common, "intentHash", "receiptId", "outcome", "artifactHash"],
  checkpoint: [...common, "logId", "treeSize", "root"],
};
function validateClaims(c) {
  if (!kinds.includes(c?.kind)) fail("INVALID_SCHEMA");
  fields(c, schemas[c.kind]);
  if (c.version !== 1) fail("INVALID_SCHEMA");
  for (const k of ["issuer", "audience", "tenant", "kid"]) id(c[k]);
  epoch(c.issuedAt);
  epoch(c.expiresAt);
  if (c.expiresAt <= c.issuedAt) fail("INVALID_TIME");
  if (c.kind === "decision") {
    digest(c.intentHash);
    id(c.nonce);
    id(c.subject);
    if (c.decision !== "ALLOW") fail("INVALID_DECISION");
  }
  if (c.kind === "receipt") {
    digest(c.intentHash);
    digest(c.artifactHash);
    id(c.receiptId);
    if (!["COMMITTED", "DENIED", "UNKNOWN"].includes(c.outcome)) fail("INVALID_OUTCOME");
  }
  if (c.kind === "checkpoint") {
    id(c.logId);
    digest(c.root);
    if (!Number.isSafeInteger(c.treeSize) || c.treeSize < 1 || c.treeSize > 1024) fail("INVALID_TREE_SIZE");
  }
  return c;
}
const signingBytes = (kind, body) => concat(enc.encode("controlplane/" + kind + "/v1\0"), body);
const parseEnvelope = (e) => {
  fields(e, ["body", "signature"]);
  let body = unb64(e.body, LIMITS.bytes),
    signature = unb64(e.signature, 64);
  if (signature.length !== 64) fail("INVALID_SIGNATURE");
  let claims = validateClaims(strictIntentParse(body));
  if (!bytesEqual(body, canonical(claims))) fail("NONCANONICAL_BODY");
  return { body, signature, claims };
};
export async function fixtureKey(kind, tenant, kid) {
  if (!kinds.includes(kind)) fail("INVALID_KIND");
  id(tenant);
  id(kid);
  // Ephemeral TEST ONLY. Private key remains a CryptoKey in process memory.
  let pair = await sub.generateKey("Ed25519", false, ["sign", "verify"]);
  let jwk = await sub.exportKey("jwk", pair.publicKey);
  return {
    privateKey: pair.privateKey,
    publicRecord: { kind, tenant, kid, jwk: { kty: jwk.kty, crv: jwk.crv, x: jwk.x, alg: "EdDSA", kid } },
  };
}
export async function signFixture(claims, key) {
  validateClaims(claims);
  if (["kind", "tenant", "kid"].some((k) => claims[k] !== key.publicRecord[k])) fail("KEY_BINDING");
  let body = canonical(claims);
  return {
    body: b64(body),
    signature: b64(
      new Uint8Array(await sub.sign("Ed25519", key.privateKey, signingBytes(claims.kind, body))),
    ),
  };
}
// Caller provides trusted pins out-of-band, never trusts keys embedded in evidence.
export async function verifyEnvelope(envelope, expected, pins) {
  const { body, signature, claims: c } = parseEnvelope(envelope);
  for (const k of ["kind", "issuer", "audience", "tenant", "kid"])
    if (typeof expected?.[k] !== "string" || c[k] !== expected[k]) fail("CONTEXT_MISMATCH");
  epoch(expected.now);
  if (expected.now < c.issuedAt || expected.now >= c.expiresAt) fail("EXPIRED_OR_NOT_YET_VALID");
  const matches = pins.filter((p) => p.kid === c.kid && p.tenant === c.tenant && p.kind === c.kind);
  if (matches.length !== 1) fail("UNKNOWN_KEY");
  const p = matches[0],
    j = p.jwk;
  fields(j, ["kty", "crv", "x", "alg", "kid"]);
  if (
    j.kty !== "OKP" ||
    j.crv !== "Ed25519" ||
    j.alg !== "EdDSA" ||
    j.kid !== p.kid ||
    unb64(j.x, 32).length !== 32
  )
    fail("INVALID_KEY");
  const key = await sub.importKey("jwk", j, "Ed25519", false, ["verify"]);
  if (!(await sub.verify("Ed25519", key, signature, signingBytes(c.kind, body)))) fail("INVALID_SIGNATURE");
  return c;
}
export async function verifyDecision(envelope, rawIntent, expected, pins) {
  const c = await verifyEnvelope(envelope, { ...expected, kind: "decision" }, pins),
    i = validateIntent(strictIntentParse(rawIntent));
  if (
    c.intentHash !== (await intentDigest(rawIntent)) ||
    i.tenant !== c.tenant ||
    i.subject !== c.subject ||
    i.audience !== c.audience ||
    i.nonce !== c.nonce ||
    c.expiresAt > i.expiry ||
    expected.now >= i.expiry ||
    expected.subject !== c.subject ||
    expected.nonce !== c.nonce
  )
    fail("INTENT_MISMATCH");
  return c;
}
export async function verifyReceipt(envelope, rawIntent, artifact, expected, pins) {
  const c = await verifyEnvelope(envelope, { ...expected, kind: "receipt" }, pins),
    i = validateIntent(strictIntentParse(rawIntent));
  if (c.intentHash !== (await intentDigest(rawIntent)) || i.tenant !== c.tenant || i.audience !== c.audience)
    fail("INTENT_MISMATCH");
  if (
    !(artifact instanceof Uint8Array) ||
    artifact.length > LIMITS.bytes ||
    hex(await sha(artifact)) !== c.artifactHash
  )
    fail("ARTIFACT_MISMATCH");
  return c;
}
const leaf = async (bytes) => sha(concat(Uint8Array.of(0), bytes)),
  node = async (l, r) => sha(concat(Uint8Array.of(1), l, r));
const split = (n) => {
  let k = 1;
  while (k * 2 < n) k *= 2;
  return k;
};
const bounds = (n, i) => {
  if (!Number.isSafeInteger(n) || n < 1 || n > 1024 || !Number.isSafeInteger(i) || i < 0 || i >= n)
    fail("INVALID_TREE_INDEX");
};
const receiptBytes = (e) => {
  let p = parseEnvelope(e);
  if (p.claims.kind !== "receipt") fail("INVALID_LEAF");
  return canonical(e);
};
export async function makeTree(receipts, index) {
  bounds(receipts.length, index);
  const seen = new Set();
  let tenant;
  for (const e of receipts) {
    const c = parseEnvelope(e).claims;
    if (c.kind !== "receipt" || (tenant !== undefined && tenant !== c.tenant) || seen.has(c.receiptId))
      fail("INVALID_TREE_LOG");
    tenant = c.tenant;
    seen.add(c.receiptId);
  }
  const hashes = await Promise.all(receipts.map((e) => leaf(receiptBytes(e))));
  async function walk(start, n, i) {
    if (n === 1) return { root: hashes[start], path: [] };
    let k = split(n);
    if (i < k) {
      let a = await walk(start, k, i),
        b = await walk(start + k, n - k, 0);
      return { root: await node(a.root, b.root), path: [...a.path, b.root] };
    }
    let b = await walk(start + k, n - k, i - k),
      a = await walk(start, k, 0);
    return { root: await node(a.root, b.root), path: [...b.path, a.root] };
  }
  const { root, path } = await walk(0, hashes.length, index);
  return { root: hex(root), treeSize: hashes.length, index, path: path.map(hex) };
}
export async function verifyInclusion(receipt, proof, checkpoint, expected, pins) {
  const c = await verifyEnvelope(checkpoint, { ...expected, kind: "checkpoint" }, pins);
  const r = await verifyEnvelope(receipt, { ...expected, kid: expected.receiptKid, kind: "receipt" }, pins);
  if (c.logId !== expected.logId || r.tenant !== c.tenant || r.issuedAt > c.issuedAt)
    fail("CONTEXT_MISMATCH");
  fields(proof, ["treeSize", "index", "path", "root"]);
  bounds(proof.treeSize, proof.index);
  if (
    proof.treeSize !== c.treeSize ||
    proof.root !== c.root ||
    !Array.isArray(proof.path) ||
    proof.path.length > 10
  )
    fail("PROOF_INVALID");
  let path = proof.path.map(fromHex),
    position = 0;
  async function reconstruct(n, i, h) {
    if (n === 1) return h;
    let k = split(n),
      onLeft = i < k;
    let subroot = await reconstruct(onLeft ? k : n - k, onLeft ? i : i - k, h);
    if (position >= path.length) fail("PROOF_INVALID");
    let sibling = path[position++];
    return onLeft ? node(subroot, sibling) : node(sibling, subroot);
  }
  let computed = await reconstruct(proof.treeSize, proof.index, await leaf(receiptBytes(receipt)));
  if (position !== path.length || hex(computed) !== c.root) fail("PROOF_INVALID");
  return {
    status: "VERIFIED_AGAINST_PINNED_TEST_CHECKPOINT",
    treeSize: c.treeSize,
    index: proof.index,
    root: c.root,
  };
}
