import sys, os
from playwright.sync_api import sync_playwright, expect

BASE = sys.argv[1]
with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM_PATH", "/tmp/chromium"),
        headless=True,
        args=["--no-sandbox", "--disable-dev-shm-usage"],
    )
    context = b.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()
    errs = []
    unexpected = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("response", lambda r: unexpected.append((r.status, r.url)) if r.status >= 400 else None)

    def navigate(slug):
        page.goto(BASE + "/apps/" + slug + "/", wait_until="domcontentloaded")
        assert page.locator("h1").count(), slug
        page.wait_for_timeout(500)

    def click(path, selector):
        with page.expect_response(lambda x: x.url.endswith(path), timeout=55000) as info:
            page.locator(selector).click()
        assert info.value.status == 200 or info.value.status == 201, (
            path,
            info.value.status,
            info.value.text()[:500],
        )

    for s in [
        "agentproof",
        "contractops",
        "datachronos",
        "dispute-trace",
        "incident-atlas",
        "infermesh",
        "labscope",
        "revenue-reconcile",
        "supplymesh",
        "visionforge",
    ]:
        navigate(s)
        if s == "agentproof":
            click("/api/run", "#run")
        elif s == "contractops":
            click("/benchmark", "#benchmark")
        elif s == "datachronos":
            page.select_option("#events", "10000")
            page.select_option("#strategy", "static")
            click("/api/plan", "#prepare")
            page.check("#ack")
            click("/api/run", "#run")
        elif s in ("dispute-trace", "incident-atlas"):
            click("/api/analyze", "#replay")
        elif s == "infermesh":
            click("/api/simulate", "#form button")
        elif s == "labscope":
            click("/run", "#run")
        elif s == "revenue-reconcile":
            click("/api/analyze", "#analyze")
        elif s == "supplymesh":
            click("/api/v1/optimize", "#go")
        elif s == "visionforge":
            expect(page.locator("#realStatus")).to_contain_text("verified-source", timeout=15000)
            page.select_option("#budget", "12")
            click("/run", "#run")
        page.wait_for_timeout(250)
        assert not errs, (s, errs)
        print("PASS browser", s, flush=True)
    print("HTTP errors observed:", unexpected, flush=True)
    assert not unexpected, unexpected
    # Existing VisionForge guest owns the stateful child; new guest sees a 429 on
    # Revenue catalog and must show recoverable HOLD, not throw or post stale data.
    second = b.new_context(viewport={"width": 800, "height": 650})
    p2 = second.new_page()
    busy_errors = []
    p2.on("pageerror", lambda e: busy_errors.append(str(e)))
    p2.goto(BASE + "/apps/revenue-reconcile/", wait_until="domcontentloaded")
    expect(p2.locator("#summary")).to_contain_text("shared guest engine is busy", timeout=15000)
    expect(p2.locator("#analyze")).to_be_disabled()
    # Same initial guest switches to stateless app, retiring VisionForge state.
    with page.expect_response(lambda x: x.url.endswith("/api/cases")) as i:
        page.goto(BASE + "/apps/revenue-reconcile/", wait_until="domcontentloaded")
    assert i.value.status == 200
    p2.locator("#load").click()
    expect(p2.locator("#summary")).to_contain_text("ready for reconciliation", timeout=15000)
    expect(p2.locator("#analyze")).to_be_enabled()
    assert not busy_errors, busy_errors
    print("PASS Revenue busy response graceful hold and retry recovery (no script errors)", flush=True)
    second.close()
    b.close()
