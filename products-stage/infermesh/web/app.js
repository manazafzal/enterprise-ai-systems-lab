const $ = (id) => document.getElementById(id),
  fmt = (v) => (v === null ? "n/a" : Number(v).toFixed(1)),
  pct = (v) => (v === null ? "n/a" : (100 * v).toFixed(1) + "%");
const table = (id, rows) => {
  $(id).replaceChildren(
    ...rows.map((row) => {
      let tr = document.createElement("tr");
      for (const v of row) {
        let td = document.createElement("td");
        td.textContent = v;
        tr.append(td);
      }
      return tr;
    }),
  );
};
let result = null,
  timer = null;
const stop = () => {
  clearInterval(timer);
  timer = null;
  $("play").textContent = "Play";
};
function active() {
  return result?.results.find((x) => x.policy === $("policy").value);
}
function renderPolicy() {
  stop();
  let p = active();
  if (!p) return;
  $("scrub").max = Math.max(0, p.events.length - 1);
  $("scrub").value = 0;
  table(
    "tenants",
    Object.entries(p.tenants).map(([k, v]) => [k, v.requests, pct(v.on_time), v.p95_ttft, v.p95_latency]),
  );
  renderEvent();
}
function renderEvent() {
  let p = active();
  if (!p || !p.events.length) return;
  let i = Number($("scrub").value),
    e = p.events[i],
    latest = {};
  for (const event of p.events.slice(0, i + 1)) if (event.worker) latest[event.worker] = event;
  $("eventIndex").textContent = i + 1 + " / " + p.events.length;
  $("eventName").textContent = e.kind;
  $("eventInfo").textContent = "t=" + e.t + " sim ms · " + (e.request ?? "—") + " · queue " + e.queue;
  $("workerCards").replaceChildren(
    ...p.workers.map((w) => {
      let d = document.createElement("div");
      d.className = "worker";
      let h = document.createElement("h3");
      h.textContent = w.id + " / " + w.model;
      let a = document.createElement("div");
      a.className = "bar";
      let b = document.createElement("div");
      b.className = "fill";
      let n = latest[w.id]?.occupied ?? 0;
      b.style.width = (n / w.capacity_blocks) * 100 + "%";
      a.append(b);
      let c = document.createElement("span");
      c.textContent =
        n +
        " / " +
        w.capacity_blocks +
        " blocks · peak " +
        w.peak_blocks +
        " · " +
        w.evictions +
        " evictions";
      d.append(h, a, c);
      return d;
    }),
  );
  let chart = $("queueChart"),
    lo = Math.max(0, i - 100),
    hi = Math.min(p.events.length, i + 100),
    max = Math.max(1, ...p.events.slice(lo, hi).map((e) => e.queue));
  chart.replaceChildren(
    ...p.events.slice(lo, hi).map((e, j) => {
      let x = document.createElement("i");
      x.style.height = Math.max(2, (e.queue / max) * 100) + "%";
      if (j + lo === i) x.className = "active";
      return x;
    }),
  );
  $("replayNote").textContent = p.events_truncated
    ? "Replay shows first " +
      p.events.length +
      " of " +
      p.events_total +
      " events; aggregate metrics cover the complete trace."
    : "Complete event stream shown. Cache block budget is simulated, not physical GPU memory.";
}
$("policy").addEventListener("change", renderPolicy);
$("scrub").addEventListener("input", renderEvent);
$("play").addEventListener("click", () => {
  if (timer) {
    stop();
    return;
  }
  if (!active()) return;
  $("play").textContent = "Pause";
  timer = setInterval(() => {
    let x = $("scrub");
    if (+x.value >= +x.max) {
      stop();
      return;
    }
    x.value = +x.value + Math.max(1, Math.floor(+x.max / 400));
    renderEvent();
  }, 75);
});
$("form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  stop();
  let button = ev.currentTarget.querySelector("button");
  button.disabled = true;
  $("status").textContent = "Computing on identical trace…";
  try {
    let f = $("trace").files[0];
    if (f && f.size > 512000) throw Error("Trace too large");
    let body = f
      ? '{"trace":' + (await f.text()) + "}"
      : JSON.stringify({ scenario: $("scenario").value, seed: +$("seed").value, count: +$("count").value });
    let response = await fetch("/api/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
    });
    let x = await response.json();
    if (!response.ok) throw Error(x.detail ?? x.error);
    result = x;
    table(
      "comparison",
      result.results.map((r) => {
        let m = r.metrics;
        return [
          r.policy,
          m.p95_ttft_ms,
          m.p95_e2e_ms,
          pct(m.deadline_miss_rate),
          pct(m.prefix_hit_rate),
          pct(m.worst_tenant_on_time),
          fmt(m.throughput_tokens_per_sim_second),
        ];
      }),
    );
    let b = result.results[0].metrics,
      c = result.results[3].metrics;
    $("verdict").textContent =
      "Cache-fair vs FCFS: deadline misses " +
      pct(b.deadline_miss_rate) +
      " → " +
      pct(c.deadline_miss_rate) +
      "; p95 TTFT " +
      b.p95_ttft_ms +
      " → " +
      c.p95_ttft_ms +
      " virtual ms. No universal winner.";
    $("status").textContent = "Complete · trace SHA-256 " + result.trace_sha256.slice(0, 20) + "…";
    $("download").disabled = false;
    renderPolicy();
  } catch (e) {
    $("status").textContent = "Run failed: " + e.message;
  } finally {
    button.disabled = false;
  }
});
$("download").addEventListener("click", () => {
  if (!result) return;
  let url = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2)], { type: "application/json" }));
  let a = document.createElement("a");
  a.href = url;
  a.download = "infermesh-replay.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
async function evidence() {
  try {
    let [b, c] = await Promise.all([
      fetch("/api/benchmark").then((r) => r.json()),
      fetch("/api/cpu-probe").then((r) => r.json()),
    ]);
    $("holdout").textContent =
      b.runs.length +
      " reproducible simulation runs · " +
      b.holdout_count +
      " holdout scenario/seed pairs · " +
      b.cache_fair_loses.length +
      " adverse metric comparisons where cache-fair loses to FCFS.";
    let list = document.createElement("ul");
    for (const x of b.cache_fair_loses.slice(0, 4)) {
      let li = document.createElement("li");
      li.textContent =
        x.scenario + " / seed " + x.seed + ": " + x.metric + " " + fmt(x.fcfs) + " → " + fmt(x.cache_fair);
      list.append(li);
    }
    $("losses").replaceChildren(list);
    $("probe").textContent = c.label;
    table(
      "cpu",
      c.summaries.map((s) => [
        s.length,
        fmt(s.full_prefill.p50_us),
        fmt(s.cached_suffix.p50_us),
        fmt(s.one_decode_token.p50_us),
        s.max_cache_parity_error.toExponential(2),
      ]),
    );
  } catch (e) {
    $("holdout").textContent = "Evidence unavailable: " + e.message;
  }
}
evidence();
$("form").requestSubmit();
