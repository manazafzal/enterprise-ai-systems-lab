from playwright.sync_api import sync_playwright
from pathlib import Path
import json

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path='/tmp/chromium', args=['--no-sandbox', '--disable-dev-shm-usage']
    )
    pg = b.new_page(viewport={'width': 1365, 'height': 900})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.goto('http://127.0.0.1:8769')
    pg.wait_for_selector('#result:not([hidden])')
    assert '2026-12-31' in pg.locator('#metrics').inner_text()
    assert pg.locator('#sources mark').count() == 3
    assert pg.locator('#portfolio tr').count() == 14
    pg.click('#delta')
    pg.wait_for_selector('#delta_result h3')
    assert pg.locator('#delta_result h3').inner_text() == 'PROPOSE REVIEW ONLY'
    assert pg.locator('#delta_result mark').count() == 2
    assert '2026-12-31' in pg.locator('#delta_result').inner_text()
    pg.click('#benchmark')
    pg.wait_for_selector('#bench table')
    assert '12/12' in pg.locator('#bench').inner_text()
    pg.screenshot(path='evidence/browser-desktop.png', full_page=True)
    pg.select_option('#contract', 'conflict')
    pg.click('#run')
    pg.wait_for_selector('#result:not([hidden])')
    assert pg.locator('#decision').inner_text() == 'REVIEW'
    assert pg.locator('#sources mark').count() == 0
    pg.select_option('#contract', 'revoked')
    pg.click('#run')
    pg.wait_for_selector('#result:not([hidden])')
    assert pg.locator('#decision').inner_text() == 'REVIEW'
    assert pg.locator('#sources mark').count() == 0
    pg.select_option('#contract', 'partial')
    pg.click('#run')
    pg.wait_for_selector('#result:not([hidden])')
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.screenshot(path='evidence/browser-mobile.png', full_page=True)
    assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errs, errs
    Path('evidence/browser-check.json').write_text(
        json.dumps(
            {
                'portfolio_rows': 14,
                'partial_citations': 3,
                'benchmark_rendered': True,
                'delta_rendered': True,
                'conflict_abstained': True,
                'revocation_abstained': True,
                'desktop_mobile': True,
                'no_console_or_page_errors': True,
                'mobile_overflow': False,
            },
            indent=2,
        )
    )
    b.close()
