import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

base = sys.argv[1]
dest = Path("../evidence-v2")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/tmp/chromium", args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = b.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "/apps/incident-atlas/")
    page.locator("#multiRun").click()
    expect(page.locator("#multiStatus")).to_contain_text("REPRODUCED_INTERVENTION_SET", timeout=30000)
    expect(page.locator("#multiMetrics")).to_contain_text("catalog + dispatch + identity")
    page.screenshot(path=str(dest / "incident-v2.png"), full_page=True)
    page.locator("#multiScenario").select_option("healthy-partial")
    page.locator("#multiRun").click()
    expect(page.locator("#multiStatus")).to_contain_text("REVIEW")
    page.goto(base + "/apps/labscope/")
    page.locator("#recordLoad").click()
    expect(page.locator("#recordStatus")).to_contain_text("BLOCK")
    expect(page.locator("#recordRows tr")).to_have_count(16)
    page.screenshot(path=str(dest / "labscope-llm.png"), full_page=True)
    page.locator("#recordKind").select_option("uci")
    page.locator("#recordLoad").click()
    expect(page.locator("#recordRows tr")).to_have_count(3)
    expect(page.locator("#recordMetrics")).to_contain_text("94.68%")
    page.screenshot(path=str(dest / "labscope-uci.png"), full_page=True)
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    print(
        "PASS V2 browser actual repair, capture REVIEW, both archive evidence sets, mobile width and no page"
        " errors"
    )
    b.close()
