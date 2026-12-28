import { PGlite } from "@electric-sql/pglite";
import fs from "node:fs";
import { generateKeyPairSync, sign, verify } from "node:crypto";
import { gateway, makeSupabaseTransport } from "../gateway.mjs";
import { fixtureKey } from "../crypto.mjs";
const root = new URL("../../../controlplane-db-stage/", import.meta.url);
export const A = "00000000-0000-0000-0000-000000000001",
  B = "00000000-0000-0000-0000-000000000002",
  U = "10000000-0000-0000-0000-000000000001",
  R = "10000000-0000-0000-0000-000000000002",
  R2 = "10000000-0000-0000-0000-000000000003",
  F = "10000000-0000-0000-0000-000000000004";
export async function fixture() {
  const db = new PGlite();
  let now = Date.now();
  for (const f of [
    "tests/bootstrap-gateway-test-auth.sql",
    ...fs
      .readdirSync(new URL("staging-migrations/", root))
      .sort()
      .map((x) => "staging-migrations/" + x),
  ])
    await db.exec(fs.readFileSync(new URL(f, root), "utf8"));
  await db.exec(fs.readFileSync(new URL("../sql/008_agentproof_bridge.sql", import.meta.url), "utf8"));
  await db.exec(
    "SET ROLE controlplane_owner; INSERT INTO controlplane.tenants VALUES ('" +
      `${A}` +
      "','Fixture A'),('" +
      `${B}` +
      "','Fixture B'); SELECT controlplane.set_member('" +
      `${A}` +
      "','" +
      `${U}` +
      "','operator',true); SELECT controlplane.set_member('" +
      `${A}` +
      "','" +
      `${R}` +
      "','reviewer',true); SELECT controlplane.set_member('" +
      `${A}` +
      "','" +
      `${R2}` +
      "','reviewer',true); SELECT controlplane.set_member('" +
      `${B}` +
      "','" +
      `${F}` +
      "','operator',true); SELECT controlplane.promote_policy('" +
      `${A}` +
      "',1,10000,2); SELECT controlplane.promote_policy('" +
      `${B}` +
      "',1,10000,1); RESET ROLE;",
  );
  const pair = generateKeyPairSync("ed25519"),
    url = "https://fixture.supabase.co";
  const make = (id, over = {}) => {
    const h = Buffer.from(JSON.stringify({ alg: "EdDSA", typ: "JWT" })).toString("base64url");
    const p = Buffer.from(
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
  // Local provider double checks cryptographic signature. NOT Supabase provider evidence.
  const fetcher = async (uri, opts) => {
    if (uri.endsWith("/auth/v1/user")) {
      try {
        const tok = opts.headers.Authorization.slice(7),
          [h, p, s] = tok.split(".");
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
    const spec = {
      issue: ["t", "subject0", "n", "a", "d"],
      intent: ["t", "subject0", "i"],
      approve: ["t", "subject0", "i", "h"],
      execute: ["t", "subject0", "i", "h", "k"],
    }[op];
    if (!spec) return json({}, 404);
    try {
      await db.exec("SET ROLE service_role");
      const q = await db.query(
        "SELECT * FROM public.agentproof_" + op + "(" + spec.map((_, i) => "$" + (i + 1)).join(",") + ")",
        spec.map((k) => (k === "h" ? Uint8Array.from(Buffer.from(a[k].slice(2), "hex")) : a[k])),
      );
      return json(
        q.rows.map((r) =>
          Object.fromEntries(
            Object.entries(r).map(([k, v]) => [
              k,
              v instanceof Uint8Array
                ? "\\x" + Buffer.from(v).toString("hex")
                : typeof v === "bigint"
                  ? String(v)
                  : v,
            ]),
          ),
        ),
      );
    } catch (e) {
      return json({ code: e.code }, 400);
    } finally {
      await db.exec("RESET ROLE");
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
  });
  return {
    db,
    make,
    app,
    keys,
    advance: (n) => (now += n),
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
