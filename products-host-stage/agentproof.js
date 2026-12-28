const b = document.getElementById("run"),
  o = document.getElementById("result");
b.onclick = async () => {
  b.disabled = true;
  o.textContent = "Executing…";
  try {
    const r = await fetch("./api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}",
    });
    o.textContent = JSON.stringify(await r.json(), null, 2);
  } catch {
    o.textContent = "Busy or unavailable; retry later.";
  } finally {
    b.disabled = false;
  }
};
