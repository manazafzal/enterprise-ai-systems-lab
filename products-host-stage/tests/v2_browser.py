import sys, os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

base = sys.argv[1]
dest = Path(os.environ.get('V2_BROWSER_EVIDENCE_DIR', '/tmp/lab-v2-browser'))
dest.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.environ.get('CHROMIUM_PATH', '/tmp/chromium'),
        args=['--no-sandbox', '--disable-dev-shm-usage'],
    )
    page = b.new_page(viewport={'width': 1440, 'height': 900})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(base + '/apps/incident-atlas/')
    page.locator('#multiRun').click()
    expect(page.locator('#multiStatus')).to_contain_text(
        'REPRODUCED_INTERVENTION_SET', timeout=30000
    )
    expect(page.locator('#multiMetrics')).to_contain_text('catalog + dispatch + identity')
    page.screenshot(path=str(dest / 'incident-v2.png'), full_page=True)
    page.locator('#multiScenario').select_option('healthy-partial')
    page.locator('#multiRun').click()
    expect(page.locator('#multiStatus')).to_contain_text('REVIEW')
    page.set_viewport_size({'width': 390, 'height': 844})
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors, errors
    print('PASS V2 browser actual repair, capture REVIEW, mobile width and no page errors')
    b.close()
