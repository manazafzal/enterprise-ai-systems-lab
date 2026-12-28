import { PGlite } from "@electric-sql/pglite";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL("../", import.meta.url));
const db = new PGlite();
try {
  console.log((await db.query("select version()")).rows);
  for (const f of [
    "tests/bootstrap-gateway-test-auth.sql",
    ...fs
      .readdirSync(root + "/staging-migrations")
      .sort()
      .map((i) => "staging-migrations/" + i),
    "tests/gateway-invariants-local.sql",
  ]) {
    console.log("RUN", f);
    await db.exec(fs.readFileSync(root + "/" + f, "utf8"));
    console.log("PASS", f);
  }
} finally {
  await db.close();
}
