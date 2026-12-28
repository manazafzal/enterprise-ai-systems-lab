"use strict";
const by = (id) => document.getElementById(id),
  el = (tag, text, cls) => {
    const n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    if (cls) n.className = cls;
    return n;
  };
let manifest = null;
const row = (values) => {
  const tr = el("tr");
  for (const x of values) tr.append(el("td", String(x)));
  return tr;
};
async function realEvidence() {
  try {
    const r = await fetch("/release-evidence");
    if (!r.ok) throw Error("unavailable");
    const x = await r.json();
    by("realGate").textContent = x.decision + " — no automatic release";
    if (!x.verified) {
      by("realStatus").textContent = "Evidence missing or integrity check failed. Release blocked.";
      return;
    }
    by("realStatus").textContent =
      x.actual_images +
      " verified-source photos · " +
      x.train_normal +
      " normal training + " +
      x.calibration_normal +
      " normal calibration + " +
      x.holdout_count +
      " held-out. Near-source similarity flagged in " +
      x.near_source_similarity_count +
      " held-out cases; physical-item independence unknown. Observed misses and review burden block release. Hash " +
      x.evidence_sha256.slice(0, 20) +
      "…";
    by("realMetrics").replaceChildren(
      ...x.algorithms.map((a) =>
        row([
          a.method,
          a.auroc.toFixed(3),
          a.defect_provisional_pass + " / " + a.defects,
          a.normal_review_or_block + " / " + a.normals,
          (100 * a.review_or_block_fraction).toFixed(1) + "%",
        ]),
      ),
    );
    by("realGroups").replaceChildren(
      ...x.algorithms.flatMap((a) =>
        a.groups.map((g) =>
          row([
            a.method + " / " + g.domain,
            g.defect_provisional_pass + " / " + g.defects,
            g.normal_review_or_block + " / " + g.normals,
            (100 * g.provisional_pass_coverage).toFixed(1) + "%",
          ]),
        ),
      ),
    );
  } catch {
    by("realGate").textContent = "BLOCK — evidence unavailable";
    by("realStatus").textContent = "No automatic release. Evidence unavailable or invalid.";
  }
}
realEvidence();
function renderCases() {
  const p = by("policy").value,
    f = by("filter").value;
  const items = manifest.cases[p].filter(
    (r) =>
      f === "all" ||
      (f === "escape" && r.split === "heldout" && r.label === 1 && r.decision === "accept") ||
      (f === "review" && r.decision === "review") ||
      (f === "negative" && r.split === "negative"),
  );
  by("cases").replaceChildren(
    ...items.map((r) => {
      const div = el("article", undefined, "card"),
        img = el("img");
      img.loading = "lazy";
      img.src = "/image/" + r.split + "/" + Number(r.id.split("-")[1]) + ".png";
      img.alt = r.id + " synthetic surface";
      div.append(
        img,
        el("strong", r.id),
        el(
          "span",
          r.decision === "accept"
            ? "PROVISIONAL ACCEPT"
            : r.decision === "reject"
              ? "PROVISIONAL REJECT"
              : "REVIEW",
          r.decision === "review" ? "review" : r.label === 1 && r.decision === "accept" ? "escape" : "pass",
        ),
        el("span", "Truth: " + r.defect + " · " + r.quality),
        el("span", r.condition),
        el("span", "Model score " + r.probability.toFixed(2)),
      );
      return div;
    }),
  );
}
by("policy").addEventListener("change", renderCases);
by("filter").addEventListener("change", renderCases);
by("controls").addEventListener("submit", async (e) => {
  e.preventDefault();
  by("run").disabled = true;
  by("status").textContent = "Generating images and fitting models…";
  by("result").hidden = true;
  try {
    const r = await fetch("/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ budget: Number(by("budget").value) }),
    });
    if (!r.ok) throw Error("Request rejected: " + r.status);
    const d = await r.json();
    manifest = d.manifest;
    by("metrics").replaceChildren(
      ...Object.entries(manifest.metrics).map(([p, m]) => {
        const tr = el("tr");
        for (const v of [
          p,
          m.auroc.toFixed(3),
          m.brier.toFixed(3),
          (100 * m.coverage).toFixed(1) + "%",
          m.defect_escapes + " / " + m.defects,
          [m.auto_confusion.tp, m.auto_confusion.tn, m.auto_confusion.fp, m.auto_confusion.fn].join(" / "),
          m.negative_review_count + " / " + m.negative_count,
        ])
          tr.append(el("td", String(v)));
        return tr;
      }),
    );
    const gate = manifest.release_qa.synthetic;
    by("syntheticGate").textContent = gate.decision + " — synthetic evidence cannot authorize release";
    by("syntheticGroups").replaceChildren(
      ...Object.entries(gate.groups).flatMap(([p, groups]) =>
        groups.map((g) =>
          row([
            p + " / " + g.condition,
            g.defect_escapes + " / " + g.defects,
            (100 * g.coverage).toFixed(1) + "%",
          ]),
        ),
      ),
    );
    by("download").href = "/runs/" + d.sha256;
    by("download").download = d.sha256 + ".json";
    by("stats").textContent =
      "Generated data · 20 seed + " +
      manifest.budget +
      (" selected labels per policy + 80 separate calibration labels. 120 held-out " +
        "images; 16 quality negatives. Measured run ") +
      (manifest.elapsed_ns / 1e9).toFixed(2) +
      " s. $0 API spend. Calibration fitted in-domain, not claimed valid under unseen conditions.";
    by("result").hidden = false;
    renderCases();
    by("status").textContent = "Completed · " + d.sha256.slice(0, 16) + "…";
  } catch (err) {
    by("status").textContent = err.message;
  } finally {
    by("run").disabled = false;
  }
});
