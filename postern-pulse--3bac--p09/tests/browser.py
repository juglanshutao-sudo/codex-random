"""Run with python tests/browser.py. Screenshots and observed UI evidence are refreshed."""
import functools
import http.server
import json
import os
import shutil
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=root))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/index.html' % server.server_port
evidence = root / 'evidence'
sols = json.loads((evidence/'solutions.json').read_text())
results = []
with sync_playwright() as pw:
    exe = os.environ.get('CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome')
    browser = pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])
    for width,height,device in [(1360,900,'desktop'),(390,844,'mobile')]:
        ctx=browser.new_context(viewport={'width':width,'height':height},has_touch=device=='mobile',reduced_motion='reduce' if device=='mobile' else 'no-preference')
        p=ctx.new_page(); errors=[];p.on('pageerror',lambda exc: errors.append(str(exc)));p.goto(url)
        def click(sel):
            target=p.locator(sel)
            if device=='mobile': target.tap()
            else: target.click()
        def move(a):
            btn=p.locator('#lane-'+str(a['lane']))
            if btn.is_enabled(): click('#lane-'+str(a['lane']))
            click('#gate-'+str(a['gate']));click('#step')
        assert p.title().startswith('Postern Pulse')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.screenshot(path=evidence/(device+'-opening.png'))
        for i,sol in enumerate(sols):
            assert p.locator('h1').inner_text()==sol['route']
            for j,a in enumerate(sol['actions']):
                move(a)
                if i==0 and j==1:
                    p.wait_for_timeout(370);p.evaluate('scrollTo(0,0)');p.screenshot(path=evidence/(device+'.png'))
                    p.reload();assert '02 / 07' in p.locator('#counter').inner_text()
                    click('#replay');click('#next');assert '01 / 07' in p.locator('#counter').inner_text()
                    click('#branch');click('#confirmBranch')
                    assert '01 / 07' in p.locator('#counter').inner_text();move(a)
                    click('#undo');move(a)
                if i==2 and j==3:
                    assert 'Edge intercept' in p.locator('#notice').inner_text()
                    p.wait_for_timeout(370);p.evaluate('scrollTo(0,0)');p.screenshot(path=evidence/(device+'-intercept.png'))
            assert 'Contract fulfilled.' in p.locator('#notice').inner_text()
            results.append({'device':device,'route':sol['route'],'result':p.locator('#notice').inner_text()})
            click('#step')
        assert '✓ Fulfilled' in p.locator('#modal').inner_text()
        click('#close');click('#guide');assert 'swap' in p.locator('#modal').inner_text();click('#close')
        ctx.set_offline(True)
        click('#atlas');click('[data-route="0"]');click('#reset');click('#confirmReset');click('#preview');assert 'Preview 01' in p.locator('#notice').inner_text()
        click('#preview');click('#lane--1')
        for _ in range(7): click('#step')
        assert 'Contract incomplete' in p.locator('#notice').inner_text()
        click('#step');assert '00 / 07' in p.locator('#counter').inner_text()
        assert not errors,errors
        ctx.close()
    results.append({'startup':'loopback HTTP; after loading, controls exercised with network offline','browser':browser.version})
    browser.close()
server.shutdown()
(evidence/'browser-results.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2))
