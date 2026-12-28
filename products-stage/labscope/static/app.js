"use strict";
const by = (id) => document.getElementById(id);
const el = (tag, text, cls) => {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
};
by("controls").addEventListener("submit", async (e) => {
  e.preventDefault();
  by("run").disabled = true;
  by("status").textContent = "Executing bounded benchmark…";
  by("result").hidden = true;
  try {
    const response = await fetch("/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ split: by("split").value, candidate: by("candidate").value }),
    });
    if (!response.ok) throw new Error("Request rejected: " + response.status);
    const env = await response.json(),
      m = env.manifest;
    by("metrics").replaceChildren(
      ...[
        ["Scored", m.pass_count + "/" + m.case_count],
        ["Outcome", m.outcome_pass_count + "/" + m.case_count],
        ["Exact", m.exact_pass_count + "/" + m.case_count],
        ["Transformed", m.metamorphic_pass_count + "/" + m.case_count],
        ["Wall time", (m.elapsed_ns / 1e6).toFixed(2) + " ms"],
      ].map(([k, v]) => {
        const x = el("div", undefined, "metric");
        x.append(el("span", k), el("strong", v));
        return x;
      }),
    );
    by("notes").textContent = m.label + " · API spend $" + m.api_spend_usd + " · " + m.compute_cost;
    by("download").href = "/runs/" + env.sha256;
    by("download").download = env.sha256 + ".json";
    const grouped = {};
    for (const r of m.results) {
      const a = (grouped[r.family] ??= [0, 0]);
      a[0] += Number(r.score_pass);
      a[1]++;
    }
    // CSP does not authorize inline style; native progress renders accessible values without it.
    by("families").replaceChildren(
      ...Object.entries(grouped).map(([name, [ok, total]]) => {
        const d = el("div", undefined, "family");
        const p = el("progress");
        p.value = ok;
        p.max = total;
        p.setAttribute("aria-label", name + " scored");
        d.append(el("span", name + " · " + ok + "/" + total + " "), p);
        return d;
      }),
    );
    by("rows").replaceChildren(
      ...m.results.map((r) => {
        const tr = el("tr");
        tr.append(el("td", r.id));
        for (const k of ["outcome_pass", "exact_pass", "metamorphic_pass"])
          tr.append(el("td", r[k] ? "PASS" : "FAIL", r[k] ? "pass" : "fail"));
        tr.append(el("td", (r.duration_ns / 1e6).toFixed(3) + " ms"));
        const td = el("td"),
          details = el("details"),
          summary = el("summary", "Input & answer");
        details.append(
          summary,
          el(
            "pre",
            JSON.stringify(
              { input: r.input, answer: r.answer, mutation: r.mutant, case_sha256: r.case_sha256 },
              null,
              2,
            ),
          ),
        );
        td.append(details);
        tr.append(td);
        return tr;
      }),
    );
    by("result").hidden = false;
    by("status").textContent =
      "Local oracle replay verified; timing not authenticated · " + env.sha256.slice(0, 16) + "…";
  } catch (err) {
    by("status").textContent = err.message;
  } finally {
    by("run").disabled = false;
  }
});

by("recordLoad").onclick = async () => {
  let k = by("recordKind").value,
    b = by("recordLoad");
  b.disabled = true;
  by("recordStatus").textContent = "Loading pinned recorded data…";
  by("recordMetrics").replaceChildren();
  by("recordRows").replaceChildren();
  by("recordDownload").hidden = true;
  try {
    let url = k === "llm" ? "/api/recorded-llm-v1" : "/api/recorded-uci-v1";
    let [resp, pr] = await Promise.all([fetch(url), fetch("/api/recorded-provenance-v1")]);
    if (!resp.ok || !pr.ok) throw Error("Recorded evidence rejected or unavailable");
    let d = await resp.json(),
      p = await pr.json();
    by("recordProvenance").textContent = JSON.stringify(p[k], null, 2);
    by("recordSource").textContent = "Source: " + p[k].source + " · " + p[k].license;
    const card = (k, v) => {
      let x = el("div", undefined, "metric");
      x.append(el("span", k), el("strong", v));
      by("recordMetrics").append(x);
    };
    const row = (label, outcome, proof) => {
      let t = el("tr"),
        td = el("td"),
        detail = el("details"),
        summary = el("summary", "Inspect actual evidence");
      detail.append(summary, el("pre", JSON.stringify(proof, null, 2)));
      td.append(detail);
      t.append(el("td", label), el("td", outcome), td);
      by("recordRows").append(t);
    };
    by("recordStatus").textContent = "BLOCK · recorded experiment only · bytes verified against local pin";
    if (k === "llm") {
      let m = d.model.metrics,
        base = d.baseline.metrics;
      card("LLM exact", m.exact + "/" + m.n);
      card("Rules exact", base.exact + "/" + base.n);
      card("Invalid LLM", m.invalid + "/" + m.n);
      card("CPU median", Math.round(m.p50_ms) + " ms");
      by("recordNotes").textContent =
        "Zero parsed false permits because every LLM output was invalid; NOT " +
        "evidence of safety. No actual tools executed.";
      d.model.rows.forEach((x) => row(x.id, x.exact ? "PASS" : "FAIL", x));
    } else {
      for (const [name, m] of Object.entries(d.results)) {
        card(name, (100 * m.accuracy).toFixed(2) + "%");
        row(name, "BLOCK · " + m.false_accept + " false accepts", {
          balanced_accuracy: m.balanced_accuracy,
          by_group: m.by_group,
          counterfactual: m.counterfactual,
          release_gate: m.release_gate,
          mutations: m.mutations,
        });
      }
      by("recordNotes").textContent =
        "External decision labels, not real procurement. All models BLOCK: missing " +
        "held-out class and limited groups. Raw per-row predictions downloadable.";
    }
    by("recordDownload").href = url;
    by("recordDownload").hidden = false;
  } catch (e) {
    by("recordStatus").textContent = e.message;
  } finally {
    b.disabled = false;
  }
};
