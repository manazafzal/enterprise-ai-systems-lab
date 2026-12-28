"""Optional actual Chromium test; not part of dependency-free core suite."""

from playwright.sync_api import sync_playwright, expect
import re
import threading, json, sys
from http.server import ThreadingHTTPServer
from server import Handler
from pathlib import Path


def run():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=__import__("os").environ.get("CHROMIUM_PATH", "/usr/bin/chromium"),
                headless=True,
                args=["--no-sandbox"],
            )
            errors = []
            page = browser.new_page(
                viewport={"width": 1440, "height": 1000}, device_scale_factor=1, accept_downloads=True
            )
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(base)
            expect(page.locator("#comparison tr")).to_have_count(4, timeout=60000)
            assert page.locator("#status").inner_text().startswith("Complete")
            assert page.locator("#cpu tr").count() == 4
            page.select_option("#scenario", "prefix-heavy")
            page.fill("#count", "100")
            page.fill("#seed", "91")
            page.get_by_role("button", name="Replay four policies").click()
            expect(page.locator("#status")).to_have_text(re.compile("^Complete"), timeout=60000)
            page.select_option("#policy", "fcfs")
            page.locator("#scrub").focus()
            page.keyboard.press("ArrowRight")
            assert " / " in page.locator("#eventIndex").inner_text()
            assert page.locator(".worker").count() == 3
            with page.expect_download() as d:
                page.locator("#download").click()
            downloaded = json.loads(Path(d.value.path()).read_text())
            assert downloaded["results"][0]["metrics"]["requests"] == 100
            page.screenshot(path="artifacts/browser-desktop.png", full_page=True)
            mobile = browser.new_page(
                viewport={"width": 390, "height": 844}, is_mobile=True, device_scale_factor=1
            )
            mobile.on("pageerror", lambda error: errors.append(str(error)))
            mobile.goto(base)
            expect(mobile.locator("#comparison tr")).to_have_count(4, timeout=60000)
            mobile.screenshot(path="artifacts/browser-mobile.png", full_page=True)
            # Tables can scroll within their own wrapper; body must not scroll horizontally.
            assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            assert not errors, errors
            print(
                "PASS: desktop and mobile Chromium; actual four-policy run, changed scenario/seed/count,"
                " scrub events, evidence fetch, downloaded JSON parsed, no uncaught JS error or page-width"
                " overflow."
            )
            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join()


if __name__ == "__main__":
    run()
