import { PGlite } from "@electric-sql/pglite";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL("../", import.meta.url));
const db = new PGlite();
try {
  console.log((await db.query("select version()")).rows);
  for (const f of [
    "tests/bootstrap-test-auth.sql",
    ...fs
      .readdirSync(root + "/migrations")
      .sort()
      .map((i) => "migrations/" + i),
    "tests/invariants.sql",
  ]) {
    console.log("RUN", f);
    await db.exec(fs.readFileSync(root + "/" + f, "utf8"));
    console.log("PASS", f);
  }
  // Explicit terminal postcondition in normal engine, independent of notice delivery.
  const r = (
    await db.query(
      "select (select count(*)::int from controlplane.effects) effects,(select " +
        "count(*)::int from controlplane.receipts) receipts,(select count(*)::int " +
        "from controlplane.replays) idempotency",
    )
  ).rows[0];
  if (r.effects !== 2 || r.receipts !== 2 || r.idempotency !== 2) throw Error(JSON.stringify(r));
  console.log("PASS terminal postconditions", r);
  console.log("11 SQL assertion groups passed; no parallel sessions tested.");
} finally {
  await db.close();
}
