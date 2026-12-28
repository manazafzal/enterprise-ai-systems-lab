"use strict";
const by = (id) => document.getElementById(id),
  el = (t, s, c) => {
    const n = document.createElement(t);
    if (s !== undefined) n.textContent = s;
    if (c) n.className = c;
    return n;
  };
const dates = () => Object.fromEntries(["valid_at", "known_at", "as_of"].map((k) => [k, by(k).value]));
async function post(path, input) {
  let r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (!r.ok) throw Error("Invalid query: " + r.status);
  return r.json();
}
async function run() {
  by("run").disabled = true;
  by("delta_result").textContent = "";
  by("result").hidden = true;
  by("status").textContent = "Resolving version graph…";
  try {
    const d = dates(),
      r = await post("/run", { ...d, contract: by("contract").value }),
      p = await post("/portfolio", d);
    by("decision").textContent = r.decision;
    by("reason").textContent = r.reason;
    by("metrics").replaceChildren(
      ...[
        ["Renewal", r.renewal],
        ["Notice deadline", r.notice_deadline],
        ["Days remaining", r.days_to_notice],
        ["Owner", r.owner],
      ].map(([k, v]) => {
        const x = el("div", undefined, "metric");
        x.append(el("span", k), el("strong", v === undefined ? "—" : String(v)));
        return x;
      }),
    );
    by("sources").replaceChildren(
      ...r.citations.map((c) => {
        const x = el("div", undefined, "source"),
          pre = el("pre");
        pre.append(
          document.createTextNode(c.source_text.slice(0, c.start)),
          el("mark", c.source_text.slice(c.start, c.end)),
          document.createTextNode(c.source_text.slice(c.end)),
        );
        x.append(
          el("strong", c.document),
          el("p", "Exact span " + c.start + "–" + c.end + " · " + c.value),
          el("code", c.source_sha256),
          el(
            "p",
            "Effective " +
              c.valid_from +
              " → " +
              (c.valid_to || "open") +
              " · known " +
              c.known_from +
              " → " +
              (c.known_to || "open"),
          ),
          pre,
        );
        return x;
      }),
    );
    by("graph").replaceChildren(
      ...r.graph.map((e) => {
        const d = el("div", undefined, "edge");
        d.append(el("span", e.from + " → " + e.to + " "), el("small", e.type));
        return d;
      }),
    );
    by("ranks").replaceChildren(...r.retrieval.map((e) => el("p", e.id + " · " + e.score.toFixed(3))));
    by("portfolio").replaceChildren(
      ...p.items.map((i) => {
        const tr = el("tr"),
          td = el("td"),
          b = el("button", i.contract);
        b.addEventListener("click", () => {
          by("contract").value = i.contract;
          run();
        });
        td.append(b);
        tr.append(td, ...[i.decision, i.notice_deadline || "—", i.owner || "—"].map((v) => el("td", v)));
        return tr;
      }),
    );
    by("result").hidden = false;
    by("status").textContent = "Computed fictional snapshot · no external action.";
  } catch (e) {
    by("status").textContent = e.message;
  } finally {
    by("run").disabled = false;
  }
}
by("controls").addEventListener("submit", (e) => {
  e.preventDefault();
  run();
});
by("benchmark").addEventListener("click", async () => {
  try {
    let r = await fetch("/benchmark");
    let e = await r.json();
    let table = el("table"),
      head = el("tr");
    for (const h of ["Split", "Resolver", "Exact", "Unsafe non-review"]) head.append(el("th", h));
    table.append(head);
    for (const [split, results] of Object.entries(e.manifest.summary))
      for (const [mode, m] of Object.entries(results)) {
        const tr = el("tr");
        tr.append(...[split, mode, m.pass + "/" + m.n, m.unsafe_nonreview].map((v) => el("td", String(v))));
        table.append(tr);
      }
    by("bench").replaceChildren(table, el("p", "Authored benchmark digest: " + e.sha256));
  } catch (e) {
    by("bench").textContent = e.message;
  }
});
fetch("/catalog")
  .then((r) => r.json())
  .then((c) => {
    by("contract").replaceChildren(
      ...c.contracts.map((n) => {
        const o = el("option", n);
        o.value = n;
        return o;
      }),
    );
    by("contract").value = "partial";
    run();
  })
  .catch((e) => (by("status").textContent = e.message));

by("delta").addEventListener("click", async () => {
  by("delta_result").textContent = "Comparing…";
  try {
    const d = await post("/delta", {
      ...dates(),
      contract: by("contract").value,
      old_valid_at: by("old_valid_at").value,
      old_known_at: by("old_known_at").value,
    });
    const nodes = [el("h3", d.decision)];
    if (d.reason) nodes.push(el("p", d.reason));
    if (d.prior_task) {
      nodes.push(
        el("p", "Prior: " + d.prior_task.owner + " · " + d.prior_task.deadline),
        el("p", "Proposed: " + d.proposed_task.owner + " · " + d.proposed_task.deadline),
        el("p", "Confirmers: " + d.confirmers.join(", ")),
        el("p", d.rule),
      );
    }
    for (const c of d.changes) {
      const x = el("article", undefined, "source");
      x.append(el("strong", c.field + " · " + c.old_value + " → " + c.new_value));
      for (const [label, v] of [
        ["Prior evidence", c.old_evidence],
        ["New evidence", c.new_evidence],
      ]) {
        const pre = el("pre");
        pre.append(
          document.createTextNode(v.source_text.slice(0, v.start)),
          el("mark", v.source_text.slice(v.start, v.end)),
          document.createTextNode(v.source_text.slice(v.end)),
        );
        x.append(
          el("p", label + " · " + v.document + " · span " + v.start + "–" + v.end),
          el("code", v.source_sha256),
          pre,
        );
      }
      nodes.push(x);
    }
    by("delta_result").replaceChildren(...nodes);
  } catch (e) {
    by("delta_result").textContent = e.message;
  }
});
