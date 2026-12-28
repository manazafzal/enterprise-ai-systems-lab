from playwright.sync_api import sync_playwright
from pathlib import Path
import json

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/tmp/chromium", args=["--no-sandbox", "--disable-dev-shm-usage"])
    pg = b.new_page(viewport={"width": 1365, "height": 980})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.goto("http://127.0.0.1:8767")
    pg.select_option("#split", "heldout")
    pg.select_option("#candidate", "exact_match")
    pg.click("#run")
    pg.wait_for_selector("#result:not([hidden])")
    assert "18/36" in pg.locator("#metrics").inner_text()
    assert "36/36" in pg.locator("#metrics").inner_text()
    assert pg.locator("#rows tr").count() == 36
    href = pg.locator("#download").get_attribute("href")
    assert pg.request.get("http://127.0.0.1:8767" + href).ok
    pg.screenshot(path="evidence/browser-desktop.png", full_page=True)
    pg.set_viewport_size({"width": 390, "height": 844})
    pg.screenshot(path="evidence/browser-mobile.png", full_page=True)
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errs, errs
    Path("evidence/browser-check.json").write_text(
        json.dumps(
            {
                "desktop": "1365x980",
                "mobile": "390x844",
                "run": "heldout/exact_match",
                "table_rows": 36,
                "manifest_download": True,
                "no_page_or_console_errors": True,
                "no_mobile_horizontal_overflow": True,
                "manifest_link": href,
            },
            indent=2,
        )
    )
    b.close()
