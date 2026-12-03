"""Replay the reported lost receipt using two live tabs on the same origin."""
import argparse
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import threading
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--baseline', action='store_true')
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
def act(page, action):
    page.locator('[data-act="'+action+'"]').click()
def finish(page):
    for d in (1,0,1):
        for a in ('flip','choose'+str(d),'next'): act(page,a)
    act(page,'choose0')
results = {}
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':375,'height':790})
    a,b,c = (ctx.new_page() for _ in range(3))
    for page in (a,b,c): page.goto(url)
    act(a,'begin')
    finish(a)
    receipt=a.locator('.receipt').inner_text()
    act(b,'begin')
    third=ctx.new_page()
    third.goto(url)
    results['new_tab_after_stale_click']=third.locator('main h1').inner_text()
    if args.baseline:
        assert results['new_tab_after_stale_click']=='先别剪线'
        assert len(third.locator('.receipt').all())==0
    else:
        assert third.locator('.receipt').inner_text()==receipt
        assert b.locator('#conflict').is_visible()
        b.screenshot(path=args.out.parent/'stale-mobile.jpg',quality=77)
        b.locator('#load-latest').click()
        assert b.locator('.receipt').inner_text()==receipt
        act(c,'begin')
        c.locator('#fork').click()
        act(c,'begin')
        act(c,'flip')
        c.locator('[data-act="choose0"]').wait_for()
        c.reload()
        assert c.locator('.plate').inner_text()=='背面'
        a.reload()
        assert a.locator('.receipt').inner_text()==receipt
        c.locator('#return-shared').click()
        assert c.locator('.receipt').inner_text()==receipt
        results['private_reattach']='same receipt; private flip survived reload'
        # Simultaneous opposite choices from exactly the same starting save.
        act(a,'restart');act(a,'reset');act(a,'begin');act(a,'flip')
        a.locator('[data-act="choose0"]').wait_for()
        b.reload()
        button='button[data-act="choose{}"]'
        a.locator(button.format(0)).evaluate("(b)=>{window.runRace=()=>b.click()}")
        b.locator(button.format(1)).evaluate("(b)=>{window.runRace=()=>b.click()}")
        for tab in (a,b):tab.evaluate("""()=>{const c=new BroadcastChannel('drawer-race');c.onmessage=window.runRace;window.raceChannel=c}""")
        c.evaluate("()=>{const c=new BroadcastChannel('drawer-race');c.postMessage('go');c.close()}")
        a.wait_for_function("document.querySelector('#conflict').open || document.querySelector('.turn')")
        b.wait_for_function("document.querySelector('#conflict').open || document.querySelector('.turn')")
        assert sum(tab.locator('#conflict').is_visible() for tab in (a,b))==1
        c.reload()
        results['simultaneous_winner']=c.locator('.turn h1').inner_text()
        # Install an original-format saved receipt and read it with new build.
        old={'version':1,'stage':'receipt','path':[1,0,1],'ending':0,'seen':False,'back':False}
        a.evaluate("(s)=>localStorage.setItem('qingpu-drawer.1369.v1',JSON.stringify(s))",old)
        a.reload()
        assert a.locator('.receipt').inner_text()==receipt
        results['legacy_v1_receipt']='restored'
    results['chromium']=browser.version
    browser.close()
server.shutdown()
args.out.write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
print(results)
