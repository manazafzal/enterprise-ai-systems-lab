from playwright.sync_api import sync_playwright
import json
from pathlib import Path

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/tmp/chromium", args=["--no-sandbox", "--disable-dev-shm-usage"])
    pg = b.new_page(viewport={"width": 1365, "height": 900})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.goto("http://127.0.0.1:8768")
    pg.click("#run")
    pg.wait_for_selector("#result:not([hidden])", timeout=15000)
    assert pg.locator("#metrics tr").count() == 4
    pg.select_option("#filter", "escape")
    assert pg.locator("#cases .card").count() == 7
    pg.screenshot(path="evidence/browser-desktop.png", full_page=True)
    pg.select_option("#filter", "negative")
    assert pg.locator("#cases .card").count() == 16
    pg.set_viewport_size({"width": 390, "height": 844})
    pg.screenshot(path="evidence/browser-mobile.png", full_page=True)
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth")
    href = pg.locator("#download").get_attribute("href")
    assert pg.request.get("http://127.0.0.1:8768" + href).ok
    assert not errors, errors
    Path("evidence/browser-check.json").write_text(
        json.dumps(
            {
                "metric_rows": 4,
                "hybrid_escapes_rendered": 7,
                "quality_negatives_rendered": 16,
                "desktop_mobile": True,
                "manifest_download": True,
                "no_errors": True,
                "no_mobile_overflow": True,
            },
            indent=2,
        )
    )
    b.close()
