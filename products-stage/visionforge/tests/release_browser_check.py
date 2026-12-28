from playwright.sync_api import sync_playwright, expect
from pathlib import Path
import json, re, tempfile, threading
import server

with tempfile.TemporaryDirectory() as d:
    s = server.make_server(0, d)
    t = threading.Thread(target=s.serve_forever, daemon=True)
    t.start()
    url = "http://127.0.0.1:" + str(s.server_port)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(
                executable_path="/tmp/chromium", args=["--no-sandbox", "--disable-dev-shm-usage"]
            )
            pg = b.new_page(viewport={"width": 1365, "height": 900})
            errors = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            pg.goto(url)
            expect(pg.locator("#realGate")).to_have_text("BLOCK — no automatic release", timeout=15000)
            expect(pg.locator("#realMetrics tr")).to_have_count(2)
            expect(pg.locator("#realGroups tr")).to_have_count(6)
            assert "3 / 24" in pg.locator("#realMetrics").inner_text()
            pg.click("#run")
            pg.wait_for_selector("#result:not([hidden])", timeout=15000)
            expect(pg.locator("#syntheticGate")).to_have_text(re.compile("^BLOCK"))
            assert pg.locator("#metrics tr").count() == 4
            assert pg.locator("#syntheticGroups tr").count() == 8
            pg.select_option("#filter", "escape")
            assert pg.locator("#cases .card").count() == 7
            pg.screenshot(path="evidence/release-qa-desktop.png", full_page=True)
            pg.select_option("#filter", "negative")
            assert pg.locator("#cases .card").count() == 16
            pg.set_viewport_size({"width": 390, "height": 844})
            pg.screenshot(path="evidence/release-qa-mobile.png", full_page=True)
            assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth")
            href = pg.locator("#download").get_attribute("href")
            r = pg.request.get(url + href)
            assert r.ok
            result = r.json()
            assert not result["manifest"]["release_qa"]["automatic_release_enabled"]
            assert not errors, errors
            Path("evidence/release-qa-browser.json").write_text(
                json.dumps(
                    {
                        "real_release_gate": "BLOCK",
                        "real_method_rows": 2,
                        "real_domain_rows": 6,
                        "synthetic_policy_rows": 4,
                        "synthetic_condition_rows": 8,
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
    finally:
        s.shutdown()
        s.server_close()
        t.join()
