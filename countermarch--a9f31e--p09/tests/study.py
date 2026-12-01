"""Compare two moves from an imported match and keep both continuations."""
import json, threading, os
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
code='TIDE1/strait/3/D3.D4.C4.D5.B5.C5.B6.D6.C7.D7.C6.E7/36df3d5d'
results=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    for mobile in (False,True):
        ctx=browser.new_context(viewport={'width':390 if mobile else 1440,'height':844 if mobile else 900},has_touch=mobile,is_mobile=mobile,reduced_motion='reduce')
        p=ctx.new_page();errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(url,wait_until='networkidle')
        def act(selector): 
            item=p.locator(selector)
            item.tap() if mobile else item.click()
        initial_geometry=p.locator('[data-cell=D3]').evaluate("""el=>({width:el.getBoundingClientRect().width,ring:getComputedStyle(el,':after').width,stroke:getComputedStyle(el,':after').borderTopWidth})""")
        act('#record');p.locator('#record-code').fill(code);act('#verify')
        act('#record');p.locator('.jump-move').nth(3).click()
        assert p.locator('#frame').inner_text()=='4 / 12 手'
        act('#study-toggle')
        targets=p.locator('#board .target').evaluate_all('(cells)=>cells.map(x=>x.dataset.cell)')
        book=p.locator('#book-line span').nth(1).inner_text()
        to=next(cell for cell in targets if cell!=book)
        act('[data-cell="'+to+'"]')
        assert p.locator('#trial-line span').nth(1).inner_text()==to
        assert p.locator('#book-line span').nth(1).inner_text()==book
        assert p.locator('#frame').inner_text()=='4 / 12 手'
        before=p.locator('#study-explain').inner_text()
        assert '出口' in before
        p.evaluate('window.scrollTo(0,0)'); p.wait_for_timeout(200)
        p.screenshot(path=root/('evidence/study-mobile.png' if mobile else 'evidence/study-desktop.png'))
        assert p.evaluate('document.documentElement.scrollWidth===innerWidth')
        act('#fork')
        p.wait_for_function("document.querySelector('#board .target') || document.querySelector('#turn').textContent.includes('获胜')")
        act('#record');branch=p.locator('#record-code').input_value()
        fork=branch.split('/')[3].split('.')
        assert fork[:4]==code.split('/')[3].split('.')[:4] and fork[4]==to
        assert code in p.locator('#saved-games option').evaluate_all('(opts)=>opts.map(o=>o.value)')
        p.locator('#saved-games').select_option(code);act('#resume-save')
        assert '获胜' in p.locator('#turn').inner_text()
        act('#record');assert p.locator('#record-code').input_value()==code
        assert not errors
        results.append(dict(viewport='390x844' if mobile else '1440x900',initial_geometry=initial_geometry,ply=4,book=book,trial=to,consequence=before,branch=branch,restored_original=code))
        ctx.close()
    browser.close()
server.shutdown()
print(json.dumps(results,ensure_ascii=False,indent=2))
