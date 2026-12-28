/* SQLite durable same-file transaction guest adapter, separate from actual PostgreSQL/Supabase paths. Node 24. */
import { DatabaseSync } from "node:sqlite";
import { generateKeyPairSync, sign, verify, createHash, randomUUID } from "node:crypto";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { gateway, makeSupabaseTransport } from "./gateway.mjs";
import { fixtureKey } from "./crypto.mjs";
export const A = "00000000-0000-0000-0000-000000000001",
  B = "00000000-0000-0000-0000-000000000002",
  U = "10000000-0000-0000-0000-000000000001",
  R = "10000000-0000-0000-0000-000000000002",
  R2 = "10000000-0000-0000-0000-000000000003",
  F = "10000000-0000-0000-0000-000000000004";
const fail = (code) => {
  throw Object.assign(new Error(code), { code });
};
const check = (b, code = "42501") => {
  if (!b) fail(code);
};
const hash = (x) => createHash("sha256").update(JSON.stringify(x)).digest("hex");
const hex = (s) => (typeof s === "string" && /^\\x[0-9a-f]{64}$/.test(s) ? s.slice(2) : fail("22023"));
const dbhex = (s) => "\\x" + s;
const nonce = (s) => typeof s === "string" && /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(s);
function schema(db) {
  db.exec(
    "\n PRAGMA foreign_keys=ON; PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;\n" +
      " CREATE TABLE tenants(id TEXT PRIMARY KEY);\n CREATE TABLE members(tenant " +
      "TEXT NOT NULL REFERENCES tenants(id),subject TEXT NOT NULL,role TEXT NOT " +
      "NULL CHECK(role IN ('operator','reviewer')),active INTEGER NOT NULL " +
      "CHECK(active IN (0,1)),epoch INTEGER NOT NULL CHECK(epoch>0),PRIMARY " +
      "KEY(tenant,subject));\n CREATE TABLE policies(tenant TEXT NOT NULL " +
      "REFERENCES tenants(id),version INTEGER NOT NULL CHECK(version>0),max_cents " +
      "INTEGER NOT NULL CHECK(max_cents BETWEEN 1 AND 50000),quorum INTEGER NOT " +
      "NULL CHECK(quorum BETWEEN 1 AND 2),digest TEXT NOT NULL " +
      "CHECK(length(digest)=64),PRIMARY KEY(tenant,version),UNIQUE(tenant,version," +
      "digest));\n CREATE TABLE pointers(tenant TEXT PRIMARY KEY,version INTEGER " +
      "NOT NULL,FOREIGN KEY(tenant,version) REFERENCES policies(tenant,version));\n " +
      "CREATE TABLE intents(tenant TEXT NOT NULL,id TEXT NOT NULL,actor TEXT NOT " +
      "NULL,actor_epoch INTEGER NOT NULL,nonce TEXT NOT NULL,policy_version " +
      "INTEGER NOT NULL,policy_digest TEXT NOT NULL,amount_cents INTEGER NOT NULL " +
      "CHECK(amount_cents BETWEEN 1 AND 50000),destination TEXT NOT NULL " +
      "CHECK(destination='local:sandbox:credit'),expires_at TEXT NOT NULL,digest " +
      "TEXT NOT NULL CHECK(length(digest)=64),PRIMARY KEY(tenant,id),UNIQUE(tenant," +
      "nonce),UNIQUE(tenant,id,digest),FOREIGN KEY(tenant,actor) REFERENCES " +
      "members(tenant,subject),FOREIGN KEY(tenant,policy_version,policy_digest) " +
      "REFERENCES policies(tenant,version,digest));\n CREATE TABLE approvals(tenant " +
      "TEXT NOT NULL,intent TEXT NOT NULL,digest TEXT NOT NULL,reviewer TEXT NOT " +
      "NULL,reviewer_epoch INTEGER NOT NULL,PRIMARY KEY(tenant,intent,reviewer)," +
      "FOREIGN KEY(tenant,intent,digest) REFERENCES intents(tenant,id,digest)," +
      "FOREIGN KEY(tenant,reviewer) REFERENCES members(tenant,subject));\n CREATE " +
      "TABLE effects(tenant TEXT NOT NULL,intent TEXT NOT NULL,digest TEXT NOT " +
      "NULL,amount_cents INTEGER NOT NULL,PRIMARY KEY(tenant,intent),FOREIGN " +
      "KEY(tenant,intent,digest) REFERENCES intents(tenant,id,digest));\n CREATE " +
      "TABLE receipts(tenant TEXT NOT NULL,seq INTEGER NOT NULL CHECK(seq>0)," +
      "intent TEXT NOT NULL,digest TEXT NOT NULL,actor TEXT NOT NULL,amount_cents " +
      "INTEGER NOT NULL,prev_hash TEXT NOT NULL CHECK(length(prev_hash)=64)," +
      "receipt_hash TEXT NOT NULL CHECK(length(receipt_hash)=64),committed_at TEXT " +
      "NOT NULL,PRIMARY KEY(tenant,seq),UNIQUE(tenant,intent),UNIQUE(tenant,intent," +
      "receipt_hash),FOREIGN KEY(tenant,intent,digest) REFERENCES intents(tenant," +
      "id,digest));\n CREATE TABLE replays(tenant TEXT NOT NULL,actor TEXT NOT NULL," +
      "idempotency_key TEXT NOT NULL,intent TEXT NOT NULL,request_digest TEXT NOT " +
      "NULL,receipt_hash TEXT NOT NULL,PRIMARY KEY(tenant,actor,idempotency_key)," +
      "UNIQUE(tenant,intent),FOREIGN KEY(tenant,intent,receipt_hash) REFERENCES " +
      "receipts(tenant,intent,receipt_hash));\n ",
  );
  for (const table of ["policies", "intents", "approvals", "effects", "receipts", "replays"]) {
    for (const op of ["UPDATE", "DELETE"])
      db.exec(
        "CREATE TRIGGER " +
          `${table}` +
          "_immutable_" +
          `${op}` +
          " BEFORE " +
          `${op}` +
          " ON " +
          `${table}` +
          " BEGIN SELECT RAISE(ABORT,'immutable evidence'); END;",
      );
  }
}
class Store {
  constructor(path, clock) {
    this.path = path;
    this.db = new DatabaseSync(path);
    this.clock = clock;
    schema(this.db);
  }
  reopen() {
    this.db.close();
    this.db = new DatabaseSync(this.path);
    this.db.exec("PRAGMA foreign_keys=ON; PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;");
  }
  get(sql, ...a) {
    return this.db.prepare(sql).get(...a);
  }
  run(sql, ...a) {
    return this.db.prepare(sql).run(...a);
  }
  tx(fn) {
    this.db.exec("BEGIN IMMEDIATE");
    try {
      let r = fn();
      this.db.exec("COMMIT");
      return r;
    } catch (e) {
      this.db.exec("ROLLBACK");
      if (e?.code?.startsWith("ERR_SQLITE") && String(e.message).includes("UNIQUE")) fail("23505");
      throw e;
    }
  }
  member(t, u, role) {
    const m = this.get("SELECT * FROM members WHERE tenant=? AND subject=? AND active=1", t, u);
    check(m && (!role || m.role === role));
    return m;
  }
  policy(t) {
    const p = this.get(
      "SELECT p.* FROM policies p JOIN pointers a ON a.tenant=p.tenant AND a.version=p.version WHERE p.tenant=?",
      t,
    );
    check(p);
    check(hash(["policy-v1", t, p.version, p.max_cents, p.quorum]) === p.digest);
    return p;
  }
  lookup(t, u, i) {
    const m = this.member(t, u);
    const z = this.get("SELECT * FROM intents WHERE tenant=? AND id=?", t, i);
    check(z && (m.role === "reviewer" || z.actor === u));
    check(this.intentHash(z) === z.digest);
    return z;
  }
  intentHash(z) {
    return hash([
      "sqlite-intent-v1",
      z.tenant,
      z.id,
      z.actor,
      z.actor_epoch,
      z.nonce,
      z.policy_version,
      z.policy_digest,
      z.amount_cents,
      z.destination,
      z.expires_at,
    ]);
  }
  receiptHash(r) {
    return hash([
      "sqlite-receipt-v1",
      r.tenant,
      r.seq,
      r.intent,
      r.digest,
      r.actor,
      r.amount_cents,
      r.prev_hash,
      r.committed_at,
    ]);
  }
  issue(a) {
    return this.tx(() => {
      let m = this.member(a.t, a.subject0, "operator"),
        p = this.policy(a.t);
      check(
        nonce(a.n) &&
          Number.isSafeInteger(a.a) &&
          a.a > 0 &&
          a.a <= p.max_cents &&
          a.d === "local:sandbox:credit",
        "22023",
      );
      let z = {
        tenant: a.t,
        id: randomUUID(),
        actor: a.subject0,
        actor_epoch: m.epoch,
        nonce: a.n,
        policy_version: p.version,
        policy_digest: p.digest,
        amount_cents: a.a,
        destination: a.d,
        expires_at: new Date(this.clock() + 300000).toISOString(),
      };
      z.digest = this.intentHash(z);
      this.run("INSERT INTO intents VALUES (?,?,?,?,?,?,?,?,?,?,?)", ...Object.values(z));
      return z;
    });
  }
  approve(a) {
    return this.tx(() => {
      const m = this.member(a.t, a.subject0, "reviewer"),
        z = this.lookup(a.t, a.subject0, a.i),
        p = this.policy(a.t);
      check(
        z.actor !== a.subject0 &&
          z.digest === hex(a.h) &&
          Date.parse(z.expires_at) > this.clock() &&
          p.version === z.policy_version,
      );
      this.run("INSERT INTO approvals VALUES (?,?,?,?,?)", a.t, a.i, z.digest, a.subject0, m.epoch);
      return null;
    });
  }
  execute(a, inject = false) {
    return this.tx(() => {
      let m = this.member(a.t, a.subject0, "operator"),
        z = this.lookup(a.t, a.subject0, a.i),
        h = hex(a.h);
      check(z.actor === a.subject0 && z.digest === h && nonce(a.k));
      const req = hash(["execute-v1", a.t, a.i, a.subject0, h]);
      const old = this.get(
        "SELECT * FROM replays WHERE tenant=? AND actor=? AND idempotency_key=?",
        a.t,
        a.subject0,
        a.k,
      );
      if (old) {
        check(old.request_digest === req, "23505");
        const r = this.get(
          "SELECT * FROM receipts WHERE tenant=? AND intent=? AND receipt_hash=?",
          a.t,
          old.intent,
          old.receipt_hash,
        );
        check(r && this.receiptHash(r) === r.receipt_hash);
        return r;
      }
      check(!this.get("SELECT 1 FROM effects WHERE tenant=? AND intent=?", a.t, a.i), "23505");
      const p = this.policy(a.t);
      check(
        z.actor_epoch === m.epoch &&
          Date.parse(z.expires_at) > this.clock() &&
          z.policy_version === p.version &&
          z.policy_digest === p.digest &&
          z.amount_cents <= p.max_cents,
      );
      const count = this.get(
        "SELECT COUNT(*) n FROM approvals a JOIN members m ON m.tenant=a.tenant AND " +
          "m.subject=a.reviewer WHERE a.tenant=? AND a.intent=? AND a.digest=? AND " +
          "a.reviewer<>? AND m.active=1 AND m.role='reviewer' AND " +
          "m.epoch=a.reviewer_epoch",
        a.t,
        a.i,
        h,
        a.subject0,
      ).n;
      check(count >= p.quorum);
      const prev = this.get(
        "SELECT seq,receipt_hash FROM receipts WHERE tenant=? ORDER BY seq DESC LIMIT 1",
        a.t,
      );
      let r = {
        tenant: a.t,
        seq: (prev?.seq ?? 0) + 1,
        intent: a.i,
        digest: h,
        actor: a.subject0,
        amount_cents: z.amount_cents,
        prev_hash: prev?.receipt_hash ?? "0".repeat(64),
        committed_at: new Date(this.clock()).toISOString(),
      };
      r.receipt_hash = this.receiptHash(r);
      this.run("INSERT INTO effects VALUES (?,?,?,?)", a.t, a.i, h, z.amount_cents);
      this.run(
        "INSERT INTO receipts (tenant,seq,intent,digest,actor,amount_cents,prev_hash," +
          "committed_at,receipt_hash) VALUES (?,?,?,?,?,?,?,?,?)",
        ...Object.values(r),
      );
      this.run("INSERT INTO replays VALUES (?,?,?,?,?,?)", a.t, a.subject0, a.k, a.i, req, r.receipt_hash);
      if (inject) fail("FAULT_AFTER_INSERTS");
      return r;
    });
  }
  seed() {
    for (const t of [A, B]) this.run("INSERT INTO tenants VALUES (?)", t);
    for (const [t, u, r] of [
      [A, U, "operator"],
      [A, R, "reviewer"],
      [A, R2, "reviewer"],
      [B, F, "operator"],
    ])
      this.run("INSERT INTO members VALUES (?,?,?,1,1)", t, u, r);
    for (const [t, q] of [
      [A, 2],
      [B, 1],
    ]) {
      this.run("INSERT INTO policies VALUES (?,1,10000,?,?)", t, q, hash(["policy-v1", t, 1, 10000, q]));
      this.run("INSERT INTO pointers VALUES (?,1)", t);
    }
  }
  close() {
    this.db.close();
  }
}
export async function fixture() {
  const dir = mkdtempSync(join(tmpdir(), "agentproof-guest-"));
  let now = Date.now(),
    store = new Store(join(dir, "guest.sqlite"), () => now);
  store.seed();
  const pair = generateKeyPairSync("ed25519"),
    url = "https://fixture.supabase.co";
  const make = (id, over = {}) => {
    const h = Buffer.from(JSON.stringify({ alg: "EdDSA", typ: "JWT" })).toString("base64url"),
      p = Buffer.from(
        JSON.stringify({
          iss: url + "/auth/v1",
          aud: "authenticated",
          role: "authenticated",
          sub: id,
          exp: Math.floor(now / 1000) + 300,
          ...over,
        }),
      ).toString("base64url");
    return h + "." + p + "." + sign(null, Buffer.from(h + "." + p), pair.privateKey).toString("base64url");
  };
  const json = (o, status = 200) =>
    new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json" } });
  const fetcher = async (uri, opts) => {
    if (uri.endsWith("/auth/v1/user")) {
      try {
        const [h, p, s] = opts.headers.Authorization.slice(7).split(".");
        if (!verify(null, Buffer.from(h + "." + p), pair.publicKey, Buffer.from(s, "base64url")))
          return json({}, 401);
        return json({ id: JSON.parse(Buffer.from(p, "base64url")).sub });
      } catch {
        return json({}, 401);
      }
    }
    if (opts.headers.Authorization !== "Bearer fixture-service-role") return json({}, 401);
    const op = uri.split("_").at(-1),
      a = JSON.parse(opts.body);
    try {
      let r;
      switch (op) {
        case "issue":
          r = store.issue(a);
          break;
        case "intent":
          r = store.lookup(a.t, a.subject0, a.i);
          break;
        case "approve":
          r = store.approve(a);
          break;
        case "execute":
          r = store.execute(a);
          break;
        default:
          return json({}, 404);
      }
      if (r)
        for (const k of ["digest", "policy_digest", "receipt_hash", "prev_hash"])
          if (r[k]) r[k] = dbhex(r[k]);
      return json(r);
    } catch (e) {
      return json({ code: e.code }, 400);
    }
  };
  const keys = new Map([
    [A, await fixtureKey("receipt", A, "fixture-a")],
    [B, await fixtureKey("receipt", B, "fixture-b")],
  ]);
  const app = gateway({
    transport: makeSupabaseTransport({
      url,
      publishableKey: "fixture-publishable",
      serviceKey: "fixture-service-role",
      fetcher,
      clock: () => now,
    }),
    signingKey: async (t) => keys.get(t),
    now: () => now,
    encoding: "sqlite-json-array-v1",
  });
  // Test-only direct store. Never exposed to guest HTTP.
  return {
    make,
    app,
    keys,
    store,
    advance: (n) => (now += n),
    db: {
      query: async (q) => ({ rows: [store.get(q)] }),
      close: async () => {
        store.close();
        rmSync(dir, { recursive: true, force: true });
      },
    },
    request: async (op, token, body) => {
      let r = await app(
        new Request("https://local.invalid/agentproof/" + op, {
          method: "POST",
          headers: { authorization: "Bearer " + token, "content-type": "application/json" },
          body: typeof body === "string" ? body : JSON.stringify(body),
        }),
      );
      return { status: r.status, body: await r.json() };
    },
  };
}
