"""Local actual browser + HTTP server, isolated synthetic scenario."""

import os, sys, subprocess, socket, time, urllib.request
from playwright.sync_api import sync_playwright, expect

sock = socket.socket()
sock.bind(('127.0.0.1', 0))
port = sock.getsockname()[1]
sock.close()
url = f'http://127.0.0.1:{port}'
p = subprocess.Popen(
    [sys.executable, 'server.py', '--port', str(port)],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
try:
    for _ in range(100):
        try:
            urllib.request.urlopen(url, timeout=0.4).close()
            break
        except OSError:
            time.sleep(0.05)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.environ.get('CHROMIUM_BIN', '/usr/bin/chromium'),
            args=['--no-sandbox', '--disable-gpu'],
        )
        page = browser.new_page(viewport={'width': 390, 'height': 844})
        page.goto(url)
        page.locator('#events').select_option('10000')
        page.locator('#scenario').select_option('late')
        page.locator('#prepare').click()
        if page.locator('#scenario').is_enabled():
            page.locator('#scenario').select_option('boundary')
            expect(page.locator("#prepare")).to_be_enabled(timeout=45_000)
            assert page.locator(
                '#review'
            ).is_hidden(), 'stale preview became visible after scenario change'
        else:
            expect(page.locator("#prepare")).to_be_enabled(timeout=45_000)
            assert page.locator('#scenario').input_value() == 'late'
            assert page.locator('#review').is_visible()
            page.locator('#scenario').select_option('boundary')
            assert page.locator('#review').is_hidden()
        page.locator('#prepare').click()
        expect(page.locator("#prepare")).to_be_enabled(timeout=45_000)
        assert page.locator('#review').is_visible()
        assert 'boundary' in page.locator('#manifest').inner_text()
        page.locator('#ack').check()
        page.locator('#run').click()
        expect(page.locator("#state")).to_contain_text("VERIFIED", timeout=45_000)
        assert 'PASS' in page.locator('#result').inner_text()
        assert page.locator('#review').is_hidden()
        assert page.locator('#scenario').is_enabled()
        print('PASS mobile preview/edit/review/run, exact equality, controls restored')
        browser.close()
finally:
    p.terminate()
    p.wait(timeout=5)
