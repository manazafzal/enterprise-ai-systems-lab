"""Browser UI -> loopback HTTP -> actual modular handler -> disposable PostgreSQL."""
from pathlib import Path
import sys, urllib.request, urllib.error, json, os
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
port=int(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
local=f'http://127.0.0.1:{port}'
routes={'/apps/incident-atlas/v3/':('atlas.html','text/html'),
        '/folio/v3-workbench.mjs':('app.mjs','text/javascript'),
        '/folio/evidence-checks.mjs':('evidence-checks.mjs','text/javascript'),
        '/folio/v3-workbench.css':('app.css','text/css')}
expected={
 'masked-chain':'Tested repair set where each repair mattered',
 'order-sensitive':'Tested recovery sequence',
 'missing-span':'Review required',
 'unstable-repeat':'Review required',
 'healthy-complete':'No failure observed',
 'budget-review':'Review required',
 'gcp-2025-06-12':'Provider’s reported attribution',
 'gcp-2026-08-20':'Provider’s reported attribution'}
records=[]
def route_handler(route):
    u=urlsplit(route.request.url)
    if u.netloc=='manazafzal.com.au' and u.path in routes:
        f,ct=routes[u.path]
        route.fulfill(status=200,content_type=ct,body=(root/'ui'/f).read_bytes())
    elif u.netloc=='cqxtkeflcmydwdtkkjwh.supabase.co' and u.path=='/functions/v1/portfolio-v3/atlas':
        # Browser network intercepted to test local target only; exact app JS not modified.
        if route.request.method=='OPTIONS':
            route.fulfill(status=204,headers={'access-control-allow-origin':'https://manazafzal.com.au',
                'access-control-allow-methods':'GET','access-control-allow-headers':'apikey,authorization,accept'})
            return
        try:
            with urllib.request.urlopen(local+u.path+'?'+u.query,timeout=10) as response:
                route.fulfill(status=response.status,headers=dict(response.headers),body=response.read())
        except urllib.error.HTTPError as e:
            route.fulfill(status=e.code,headers=dict(e.headers),body=e.read())
    else: route.abort()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'),
        args=['--no-sandbox','--disable-gpu'])
    for width,height in [(1440,900),(390,844)]:
        page=browser.new_page(viewport=dict(width=width,height=height)); errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.route('**/*',route_handler)
        page.goto('https://manazafzal.com.au/apps/incident-atlas/v3/')
        for case,label in expected.items():
            page.locator('#view').select_option(case);page.locator('#run').click()
            page.wait_for_function("document.getElementById('run').disabled===false")
            status=page.locator('#server-status').inner_text()
            assert status.startswith('LIVE SERVER RESPONSE'),(case,status,page.locator('#result').inner_text())
            text=page.locator('#result').inner_text()
            assert label in text,(case,label,text[:250])
            assert page.locator('#result details').count()==1
            data=json.loads(page.locator('#result details pre').text_content())
            assert data['incident']['case']==case and data['health']['all_replay_checks_pass'] is True
            assert not data['health']['live_processes_reexecuted']
            if case=='masked-chain':
                assert '84' in text and 'No global minimum is claimed' in text
                assert 'Two visible failures (s02 and s14) initially mask a third (s04)' in text
                page.screenshot(path=str(out/f'atlas-{width}.png'))
            records.append({'viewport':[width,height],'case':case,'label':label,
                'raw_status':data['audit_outcomes'][-1]['status']})
        assert not errors,errors
        page.close()
    # Simulate failed local dependency; no fabricated fallback.
    urllib.request.urlopen(local+'/__fixture/down',timeout=5).close()
    page=browser.new_page();page.route('**/*',route_handler)
    page.goto('https://manazafzal.com.au/apps/incident-atlas/v3/')
    page.locator('#run').click()
    page.wait_for_function("document.getElementById('run').disabled===false")
    assert 'Evidence unavailable or inconsistent' in page.locator('#server-status').inner_text()
    assert page.locator('#result details').count()==0
    records.append({'dependency':'paused local RPC bridge','status':page.locator('#server-status').inner_text()})
    browser.close()
(out/'atlas-local-browser.json').write_text(json.dumps(records,indent=2))
print('PASS',len(records),'checks; exact UI and actual handler, local PG replay, no hosted calls')
