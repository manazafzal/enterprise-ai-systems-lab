from playwright.sync_api import sync_playwright, expect
import os

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.environ.get("CHROMIUM", "/tmp/chromium"),
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--single-process"],
    )
    page = b.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    url = "http://127.0.0.1:18838/"
    page.goto(url)
    expect(page.locator("#status")).to_contain_text("OPTIMAL", timeout=10000)
    assert page.locator("#reviewPanel").is_visible()
    page.screenshot(path="evidence/ui-desktop.png", full_page=True)
    page.locator("#primary-qualified").uncheck()
    assert not page.locator("#reviewPanel").is_visible()
    page.locator("#go").click()
    expect(page.locator("#status")).to_contain_text("OPTIMAL", timeout=10000)
    assert "primary" in page.locator("#allocation").inner_text()
    page.locator("#accept").click()
    expect(page.locator("#reviewResult")).to_contain_text("accept_for_planning", timeout=10000)
    page.locator("#budget").fill("0")
    page.locator("#floor").fill("99")
    page.locator("#go").click()
    expect(page.locator("#status")).to_contain_text("INFEASIBLE", timeout=10000)
    assert not page.locator("#reviewPanel").is_visible()
    page.screenshot(path="evidence/ui-infeasible.png", full_page=True)
    assert not errors, errors
    print(
        "Desktop solved, edited qualification, accepted exact plan for review, infeasible hold verified; no"
        " page errors."
    )
    mobile = b.new_page(
        viewport={"width": 390, "height": 844}, is_mobile=True, device_scale_factor=1, has_touch=True
    )
    mobile.goto(url)
    expect(mobile.locator("#status")).to_contain_text("OPTIMAL", timeout=10000)
    print(
        "mobile viewport/document widths",
        mobile.evaluate("[window.innerWidth,document.documentElement.scrollWidth]"),
    )
    mobile.screenshot(path="evidence/ui-mobile.png", full_page=True)
    b.close()
