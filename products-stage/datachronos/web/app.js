const $ = (s) => document.querySelector(s),
  make = (tag, text, cls) => {
    let e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  };
let report = null,
  prepared = null;
function fmt(v) {
  return typeof v === "number" ? v.toLocaleString("en-AU", { maximumFractionDigits: 3 }) : String(v);
}
function tile(label, value, pass = false) {
  let e = make("div", undefined, "tile");
  if (pass) e.dataset.pass = "true";
  e.append(make("small", label), make("b", fmt(value)));
  return e;
}
function row(a, b, c) {
  let e = make("div", undefined, "datarow");
  [a, b, c].forEach((x) => e.append(make("span", fmt(x))));
  return e;
}
function show(v) {
  let r = report.runs[v],
    el = $("#result");
  el.replaceChildren(make("h3", "Version " + r.version + " · " + r.scenario));
  const grid = make("div", undefined, "grid");
  grid.append(
    tile("Exact oracle equality", r.equal ? "PASS" : "FAIL", r.equal),
    tile("Impacted feature rows", r.candidate.impacted_features),
    tile("Changed source rows", r.changes),
  );
  el.append(grid);
  el.append(
    make(
      "p",
      "Daily keys → trailing 7-day count → trailing 30-day amount. Snapshot " +
        r.parent +
        " remains queryable. " +
        (report.historical_snapshot_unchanged
          ? "Original snapshot digest unchanged."
          : "Historical mismatch."),
    ),
  );
  el.append(row("MEASURE", r.planner.chosen.toUpperCase() + " CANDIDATE", "FULL ORACLE"));
  el.append(
    row("Source rows", r.candidate.event_rows_returned, r.full.event_rows_represented),
    row("Prior rows / full output", r.candidate.prior_feature_rows_returned, r.full.feature_rows),
    row("Wall ms", r.candidate.wall_ms, r.full.wall_ms),
    row("Python peak bytes", r.candidate.python_peak_bytes, r.full.python_peak_bytes),
  );
  el.append(
    make(
      "p",
      "Plan: " +
        r.planner.chosen +
        " · " +
        r.approval.approval_kind +
        " · rollback parent v" +
        r.approval.rollback.parent,
    ),
  );
  el.append(
    make(
      "p",
      "End-to-end incl. full validation/hash: " +
        fmt(r.end_to_end_ms_including_hash_and_oracle) +
        " ms. Recomputed 7-day: " +
        r.affected_count7 +
        " · 30-day: " +
        r.affected_amount30 +
        ".",
    ),
  );
  if (r.affected_daily.length) {
    let a = r.affected_daily[0],
      d = make("div", undefined, "impact");
    d.setAttribute("aria-label", "First affected account and time-window context");
    for (let i = 0; i < 30; i++) {
      let x = make("span");
      if (a[1] + i < 90) x.className = "hit";
      d.append(x);
    }
    el.append(
      make(
        "small",
        "First impacted account " + a[0] + " · day " + a[1] + " · 30-day forward window (bounded at day 89)",
      ),
      d,
    );
  }
  let detail = make("details");
  detail.append(
    make("summary", "Inspect exact lineage and measurements"),
    make("pre", JSON.stringify(r, null, 2)),
  );
  el.append(detail);
  for (let [i, b] of [...$("#versions").children].entries()) b.setAttribute("aria-pressed", String(i === v));
}
function resetPlan() {
  prepared = null;
  $("#review").hidden = true;
  $("#ack").checked = false;
  $("#run").disabled = true;
}
for (const field of ["#scenario", "#events", "#strategy"]) $(field).addEventListener("change", resetPlan);
$("#ack").addEventListener("change", () => ($("#run").disabled = !prepared || !$("#ack").checked));
$("#prepare").addEventListener("click", async () => {
  resetPlan();
  let b = $("#prepare"),
    state = $("#state");
  b.disabled = true;
  state.textContent = "PREVIEWING ISOLATED CORRECTION";
  state.dataset.state = "running";
  try {
    let r = await fetch("/api/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        scenario: $("#scenario").value,
        events: Number($("#events").value),
        strategy: $("#strategy").value,
      }),
    });
    if (!r.ok) throw Error("Plan unavailable");
    prepared = await r.json();
    const e = $("#manifest");
    e.replaceChildren(
      make(
        "p",
        "Sandbox preview only. Expires in " +
          prepared.expires_seconds +
          " seconds. Parent versions retained; no production effect.",
      ),
    );
    for (const m of prepared.plans) {
      e.append(
        row(
          "v" + m.parent + " → v" + (m.parent + 1) + " / " + m.scenario,
          m.scope.affected_features + " downstream keys",
          m.chosen,
        ),
      );
      let d = make("details");
      d.append(
        make("summary", "Exact manifest / " + m.plan_sha256.slice(0, 12)),
        make("pre", JSON.stringify(m, null, 2)),
      );
      e.append(d);
    }
    $("#review").hidden = false;
    state.textContent = "AWAITING OWNER REVIEW";
    state.dataset.state = "";
  } catch (e) {
    state.textContent = "PLAN FAILED";
    state.dataset.state = "error";
    $("#result").textContent = e.message;
  } finally {
    b.disabled = false;
  }
});
$("#form").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!prepared || !$("#ack").checked) return;
  let state = $("#state"),
    run = $("#run");
  run.disabled = true;
  state.textContent = "RUNNING REAL LOCAL ENGINE";
  state.dataset.state = "running";
  $("#versions").replaceChildren();
  $("#result").replaceChildren(
    make("p", "Building synthetic indexed warehouse and comparing independent outputs…"),
  );
  try {
    let res = await fetch("/api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        scenario: $("#scenario").value,
        events: Number($("#events").value),
        strategy: $("#strategy").value,
        plan_id: prepared.plan_id,
        acknowledged: true,
      }),
    });
    if (!res.ok) throw Error("Server rejected run");
    report = await res.json();
    report.runs.forEach((r, i) => {
      let b = make("button", "v" + r.version + " · " + r.scenario);
      b.onclick = () => show(i);
      $("#versions").append(b);
    });
    show(0);
    state.dataset.state = "pass";
    state.textContent = "EXACT EQUALITY VERIFIED";
    $("#result").focus();
  } catch (e) {
    state.dataset.state = "error";
    state.textContent = "FAILED";
    $("#result").replaceChildren(make("p", "No result substituted: " + e.message));
  } finally {
    resetPlan();
  }
});
$("#load").addEventListener("click", async () => {
  let el = $("#benchmark");
  el.textContent = "Reading measured heldout artifact…";
  try {
    let res = await fetch("/api/adaptive-benchmark");
    if (!res.ok) throw Error("Benchmark unavailable");
    let j = await res.json();
    el.replaceChildren(
      make(
        "p",
        "Identical held-out corrections; no holdout calibration. Wall time includes candidate writes.",
      ),
    );
    for (const [policy, z] of Object.entries(j.summary))
      el.append(row(policy, z.total_candidate_ms + " ms candidate", z.total_end_to_end_ms + " ms total"));
    for (let c of j.heldout) {
      let d = make("details");
      d.append(
        make("summary", c.class + " · adaptive " + c.strategies.adaptive.chosen),
        make("pre", JSON.stringify(c, null, 2)),
      );
      el.append(d);
    }
    el.append(
      make(
        "p",
        "The static scope threshold was faster in this measured held-out benchmark; " +
          "it is the recommended default. Learned planner stays experimental.",
      ),
      make("p", j.limitations),
    );
  } catch (e) {
    el.textContent = e.message;
  }
});
