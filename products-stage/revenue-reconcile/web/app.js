const el = (id) => document.getElementById(id);
const text = (tag, v) => {
  let x = document.createElement(tag);
  x.textContent = v;
  return x;
};
const busy =
  "The shared guest engine is busy or unavailable. Retry “Load original documents” shortly. No posting.";
async function fetchJSON(path) {
  const r = await fetch(path),
    v = await r.json();
  if (!r.ok || !v || typeof v !== "object" || v.error) throw Error("unavailable");
  return v;
}
function hold(message = busy) {
  el("summary").textContent = message;
  el("packet").replaceChildren();
  el("evidence").textContent = "";
  el("analyze").disabled = true;
}
async function load() {
  try {
    if (!el("case").options.length) {
      const v = await fetchJSON("/api/cases");
      if (!Array.isArray(v.cases) || !v.cases.length || !v.cases.every((c) => typeof c === "string"))
        throw Error("catalog unavailable");
      for (const c of v.cases) {
        const o = text("option", c);
        o.value = c;
        el("case").append(o);
      }
    }
    const v = await fetchJSON("/api/case/" + el("case").value);
    if (!Array.isArray(v.documents) || !v.documents.length) throw Error("documents unavailable");
    el("docs").value = JSON.stringify(v.documents, null, 2);
    el("analyze").disabled = false;
    el("summary").textContent = "Original fixture loaded; ready for reconciliation.";
    return true;
  } catch {
    el("docs").value = "";
    hold();
    return false;
  }
}
el("load").onclick = load;
el("case").onchange = load;
el("analyze").onclick = async () => {
  try {
    const r = await fetch("/api/analyze", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ documents: JSON.parse(el("docs").value) }),
    });
    const v = await r.json();
    if (!r.ok || !v.exact || !v.erp || !v.fuzzy) throw Error("invalid request");
    el("summary").replaceChildren();
    el("packet").replaceChildren();
    for (const [k, p] of Object.entries(v)) {
      let t = text("div", k.toUpperCase() + " · " + p.status + " · " + p.reason);
      t.className = "tile " + (p.status === "HOLD" ? "hold" : "pass");
      el("summary").append(t);
    }
    for (const f of v.exact.review_packet ?? []) {
      const h = text("h3", f.invoice.line_id + " · " + f.currency + " " + f.net_cents + " cents net");
      el("packet").append(h);
      const list = text(
        "p",
        f.allocations
          .map(
            (a) =>
              a.receipt.line_id +
              " → " +
              a.allocated_qty +
              " " +
              f.unit +
              " / " +
              a.allocated_cents +
              " cents",
          )
          .join(" | "),
      );
      el("packet").append(list);
    }
    el("evidence").textContent = JSON.stringify(v.exact, null, 2);
  } catch {
    hold();
  }
};
el("analyze").disabled = true;
load();
