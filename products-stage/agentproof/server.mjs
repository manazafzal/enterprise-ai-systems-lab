import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import { fixture, A, U, R, R2, F } from "./tests/fixture.mjs";
export async function start(port = 0) {
  const f = await fixture();
  let busy = false;
  const s = createServer(async (req, res) => {
    if (req.method === "GET" && req.url === "/") {
      res.writeHead(200, {
        "content-type": "text/html; charset=utf-8",
        "cache-control": "no-store",
        "content-security-policy":
          "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; " +
          "connect-src 'self'; frame-ancestors 'none'",
      });
      res.end(await readFile(new URL("web/index.html", import.meta.url)));
      return;
    }
    if (req.method === "GET" && req.url === "/ui.js") {
      res.writeHead(200, { "content-type": "text/javascript" });
      res.end(await readFile(new URL("web/ui.js", import.meta.url)));
      return;
    }
    if (!["/agentproof/issue", "/agentproof/approve", "/agentproof/execute"].includes(req.url)) {
      res.writeHead(404);
      res.end();
      return;
    }
    if (busy) {
      res.writeHead(503, { "content-type": "application/json" });
      res.end('{"error":"LOCAL_FIXTURE_BUSY"}');
      return;
    }
    busy = true;
    try {
      const chunks = [];
      let len = 0;
      for await (const c of req) {
        len += c.length;
        if (len > 8192) {
          res.writeHead(413);
          res.end();
          return;
        }
        chunks.push(c);
      }
      const r = await f.app(
        new Request("http://127.0.0.1:" + s.address().port + req.url, {
          method: req.method,
          headers: req.headers,
          body: Buffer.concat(chunks),
        }),
      );
      res.writeHead(r.status, Object.fromEntries(r.headers));
      res.end(await r.text());
    } catch {
      res.writeHead(500);
      res.end();
    } finally {
      busy = false;
    }
  });
  await new Promise((r, j) => {
    s.once("error", j);
    s.listen(port, "127.0.0.1", r);
  });
  return {
    server: s,
    fixture: f,
    url: "http://127.0.0.1:" + s.address().port,
    close: async () => {
      await new Promise((r) => s.close(r));
      await f.db.close();
    },
  };
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const d = await start(Number(process.argv[2] ?? 8777));
  console.log("LOCAL FIXTURE ONLY", d.url, "tenant", A);
  console.log("Ephemeral local TEST tokens, expire in five minutes; do not log or publish.");
  console.log(
    "Operator:",
    d.fixture.make(U),
    "\nReviewer 1:",
    d.fixture.make(R),
    "\nReviewer 2:",
    d.fixture.make(R2),
    "\nOther tenant:",
    d.fixture.make(F),
  );
  process.on("SIGINT", async () => {
    await d.close();
    process.exit(0);
  });
}
