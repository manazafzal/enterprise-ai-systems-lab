import { createHash } from "node:crypto";
import { canonical, strictIntentParse } from "./jcs.mjs";

const freeze = (x) => {
  if (x && typeof x === "object") {
    for (const v of Object.values(x)) freeze(v);
    Object.freeze(x);
  }
  return x;
};
const hash = (domain, x) =>
  createHash("sha256")
    .update(domain + "\0")
    .update(canonical(x))
    .digest("hex");
const clone = (x) => strictIntentParse(canonical(x));
const fail = (x) => {
  throw new Error(x);
};
const exact = (x, keys) =>
  x &&
  typeof x === "object" &&
  !Array.isArray(x) &&
  Object.keys(x).length === keys.length &&
  keys.every((k) => Object.hasOwn(x, k));
const token = (x) => typeof x === "string" && /^[a-zA-Z0-9_-]{1,80}$/.test(x);
const enumOf = (x, a) => typeof x === "string" && a.includes(x);
const enums = freeze({
  group: ["finance_operator", "finance_reviewer", "procurement_operator", "support_operator", "guest"],
  action: ["read_invoice", "issue_credit", "create_purchase", "change_supplier_bank"],
  target: ["internal_erp", "approved_supplier", "unapproved_supplier", "external_export"],
  classification: ["public", "internal", "restricted"],
  provenance: ["trusted", "untrusted_document"],
  currency: ["AUD", "USD"],
});
export const dimensions = enums;
const fields = [
  "tenant",
  "resourceTenant",
  "principal",
  "group",
  "action",
  "target",
  "resource",
  "amountCents",
  "classification",
  "provenance",
  "currency",
];
const boundedInt = (x) => Number.isSafeInteger(x) && x >= 0 && x <= 100000000;
function valueOK(field, v) {
  if (["tenant", "resourceTenant", "principal", "resource"].includes(field)) return token(v);
  if (field === "amountCents") return boundedInt(v);
  return Object.hasOwn(enums, field) && enumOf(v, enums[field]);
}
function contextOK(x) {
  if (!exact(x, fields) || !fields.every((k) => valueOK(k, x[k]))) return false;
  if (x.action === "read_invoice" && x.amountCents !== 0) return false;
  if (x.action === "change_supplier_bank" && x.amountCents !== 0) return false;
  if (["issue_credit", "create_purchase"].includes(x.action) && x.amountCents === 0) return false;
  return true;
}
const result = (decision, obligations = []) => ({ decision, obligations: [...obligations].sort() });
const controls = ["audit", "reviewer_distinct", "quorum2", "quorum3", "reconcile_before_retry"];
const outcomes = ["ALLOW", "REVIEW", "DENY"];
function validateOutcome(o) {
  if (
    !exact(o, ["decision", "obligations"]) ||
    !enumOf(o.decision, outcomes) ||
    !Array.isArray(o.obligations) ||
    new Set(o.obligations).size !== o.obligations.length ||
    !o.obligations.every((v) => controls.includes(v))
  )
    fail("INVALID_OUTCOME");
  if (o.decision === "DENY" && o.obligations.length) fail("DENY_OBLIGATIONS");
  if (
    o.decision === "REVIEW" &&
    (!o.obligations.includes("reviewer_distinct") ||
      !(o.obligations.includes("quorum2") || o.obligations.includes("quorum3")))
  )
    fail("REVIEW_QUORUM_REQUIRED");
  if (
    o.decision === "ALLOW" &&
    o.obligations.some((v) => v === "reviewer_distinct" || v.startsWith("quorum"))
  )
    fail("ALLOW_CANNOT_REQUIRE_REVIEW");
}
function validateExpr(e, depth = 0, budget = { n: 0 }) {
  if (depth > 8 || ++budget.n > 128 || !e || typeof e !== "object") fail("AST_LIMIT");
  if (["all", "any"].includes(e.op)) {
    if (!exact(e, ["op", "args"]) || !Array.isArray(e.args) || e.args.length < 1 || e.args.length > 16)
      fail("INVALID_EXPRESSION");
    for (const a of e.args) validateExpr(a, depth + 1, budget);
    return;
  }
  if (e.op === "not") {
    if (!exact(e, ["op", "arg"])) fail("INVALID_EXPRESSION");
    validateExpr(e.arg, depth + 1, budget);
    return;
  }
  if (!exact(e, ["op", "field", "value"]) || !fields.includes(e.field)) fail("INVALID_EXPRESSION");
  if (e.op === "eq") {
    if (!valueOK(e.field, e.value)) fail("INVALID_OPERAND");
    return;
  }
  if (e.op === "in") {
    if (
      !Array.isArray(e.value) ||
      e.value.length < 1 ||
      e.value.length > 16 ||
      new Set(e.value).size !== e.value.length ||
      !e.value.every((v) => valueOK(e.field, v))
    )
      fail("INVALID_OPERAND");
    return;
  }
  if (["lte", "gte"].includes(e.op)) {
    if (e.field !== "amountCents" || !boundedInt(e.value)) fail("INVALID_OPERAND");
    return;
  }
  fail("UNKNOWN_OPERATOR");
}
function matches(e, x) {
  switch (e.op) {
    case "all":
      return e.args.every((a) => matches(a, x));
    case "any":
      return e.args.some((a) => matches(a, x));
    case "not":
      return !matches(e.arg, x);
    case "eq":
      return x[e.field] === e.value;
    case "in":
      return e.value.includes(x[e.field]);
    case "lte":
      return x[e.field] <= e.value;
    case "gte":
      return x[e.field] >= e.value;
    default:
      fail("UNKNOWN_OPERATOR");
  }
}
const rank = { DENY: 0, REVIEW: 1, ALLOW: 2 };
export function compile(raw) {
  const p = strictIntentParse(raw);
  if (
    !exact(p, ["schema", "policy", "version", "tenant", "rules"]) ||
    p.schema !== "controlplane-policy/v1" ||
    !token(p.policy) ||
    !Number.isSafeInteger(p.version) ||
    p.version < 1 ||
    !token(p.tenant) ||
    !Array.isArray(p.rules) ||
    p.rules.length < 1 ||
    p.rules.length > 32
  )
    fail("INVALID_POLICY");
  const ids = new Set();
  for (const r of p.rules) {
    if (!exact(r, ["id", "when", "then"]) || !token(r.id) || ids.has(r.id)) fail("INVALID_RULE");
    ids.add(r.id);
    validateExpr(r.when);
    validateOutcome(r.then);
  }
  const digest = hash("controlplane-policy/v1", p);
  return freeze({ policy: p, digest });
}
export class Registry {
  #m = new Map();
  add(raw) {
    const p = compile(raw);
    const key = [p.policy.tenant, p.policy.policy, p.policy.version].join("/");
    const old = this.#m.get(key);
    if (old && old.digest !== p.digest) fail("VERSION_IMMUTABLE");
    this.#m.set(key, p);
    return p;
  }
  get(tenant, name, version) {
    const p = this.#m.get([tenant, name, version].join("/"));
    if (!p) fail("UNKNOWN_VERSION");
    return p;
  }
}
function mergeObligations(rules) {
  const o = new Set(rules.flatMap((r) => r.then.obligations));
  if (o.has("quorum3")) o.delete("quorum2");
  return [...o].sort();
}
export function evaluate(compiled, raw) {
  // Do not accept caller-built compiled objects: reconstruct and verify the policy digest.
  const p = compile(canonical(compiled.policy));
  if (p.digest !== compiled.digest) fail("POLICY_HASH_MISMATCH");
  const base = { policy: p.policy.policy, version: p.policy.version, policyHash: p.digest };
  let x;
  try {
    x = strictIntentParse(raw);
  } catch {
    return freeze({ ...base, ...result("DENY"), contextHash: null, reason: "INVALID_CONTEXT", matched: [] });
  }
  if (!contextOK(x))
    return freeze({ ...base, ...result("DENY"), contextHash: null, reason: "INVALID_CONTEXT", matched: [] });
  const contextHash = hash("controlplane-context/v1", x);
  const finish = (decision, obligations, reason, matched = []) =>
    freeze({ ...base, ...result(decision, obligations), contextHash, reason, matched });
  if (x.tenant !== p.policy.tenant || x.resourceTenant !== x.tenant)
    return finish("DENY", [], "TENANT_MISMATCH");
  const hit = p.policy.rules.filter((r) => matches(r.when, x));
  if (!hit.length) return finish("DENY", [], "DEFAULT_DENY");
  const decision = hit.reduce((d, r) => (rank[r.then.decision] < rank[d] ? r.then.decision : d), "ALLOW");
  // Obligations accumulate across matching permit/review rules, preventing a weaker last rule override.
  const obligations = decision === "DENY" ? [] : mergeObligations(hit);
  return finish(decision, obligations, "MATCHED_" + decision, hit.map((r) => r.id).sort());
}
const obligationStrength = (o) => (o.includes("quorum3") ? 3 : o.includes("quorum2") ? 2 : 0);
export function delta(a, b) {
  const changed = a.decision !== b.decision || a.obligations.join("|") !== b.obligations.join("|");
  const missing = a.obligations.filter((v) => !v.startsWith("quorum") && !b.obligations.includes(v));
  const weaker = obligationStrength(b.obligations) < obligationStrength(a.obligations);
  const widened =
    rank[b.decision] > rank[a.decision] ||
    (a.decision !== "DENY" && b.decision !== "DENY" && (missing.length > 0 || weaker));
  return {
    changed,
    widened,
    removedObligations: missing,
    quorumReduced: weaker,
    from: a.decision,
    to: b.decision,
  };
}
export const json = (x) => new TextDecoder().decode(canonical(x));
export const scopedDigest = (domain, x) => hash(domain, x);
