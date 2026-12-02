"""Race two human moves and pending AI replies, then recover both from a fresh tab."""
import os, json, threading
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
def read(p):
    p.locator('#record').click()
    code=p.locator('#record-code').input_value()
    p.locator('#close').click()
    return code
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    ctx=browser.new_context(reduced_motion='reduce')
    a,b=ctx.new_page(),ctx.new_page()
    a.goto(url);b.goto(url)
    # Freeze each page's timers for a deterministic interleaving.
    for p in [a,b]:
        p.clock.install();p.clock.pause_at('2030-01-01T10:00:00')
    a.locator('[data-cell=D3]').click();b.locator('[data-cell=B2]').click()
    assert a.locator('#turn').inner_text()==b.locator('#turn').inner_text()=='青标推演中'
    b.clock.run_for(350);a.clock.run_for(350)
    ac,bc=read(a),read(b)
    assert ac!=bc
    a.reload();b.reload()
    assert read(a)==ac and read(b)==bc,'refresh must retain its own tab branch'
    a.close();b.close()
    c=ctx.new_page();c.goto(url)
    for code in [bc,ac]:
        c.locator('#record').click()
        assert {ac,bc}<=set(c.locator('#saved-games option').evaluate_all('(opts)=>opts.map(o=>o.value)'))
        c.locator('#saved-games').select_option(code)
        c.locator('#resume-save').click()
        assert read(c)==code
    # Migrate a one-key V1 save and preserve it when starting a different map.
    old=browser.new_context().new_page();old.goto(url)
    old.evaluate("(code)=>localStorage.setItem('countermarch.tideline.session.v1',code)",bc)
    old.reload();assert read(old)==bc
    old.locator('#new').click();old.locator('#layout-choice').select_option('basin');old.locator('#start').click()
    old.locator('#record').click();old.locator('#saved-games').select_option(bc);old.locator('#resume-save').click()
    assert read(old)==bc
    print(json.dumps(dict(branchA=ac,branchB=bc,interleaving='A human, B human, B AI, A AI',refresh='each retained its own branch',cold_open='both recovered after closing the two tabs',legacy='V1 branch recovered after starting new map'),ensure_ascii=False,indent=2))
    browser.close()
server.shutdown()
