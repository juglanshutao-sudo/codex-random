"""Real browser actions on an offline file. Requires Playwright and Chromium."""
from pathlib import Path
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
evidence=root/'docs/evidence'
def loc(page,id): return page.locator('#'+id)
def capture(p,name):
    p.screenshot(path=str(evidence/(name+'.jpg')),type='jpeg',quality=85)
def check(p):
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
def click_face(p, face, touch=False):
    # The rectangular center of a triangle's bounding box can lie on a shared edge.
    data=p.locator(f'[data-face="{face}"]').evaluate(r"""el=>{
      const seg=el.getAttribute('d').match(/-?\d+(?:\.\d+)?/g).slice(0,6).map(Number);
      const pt=new DOMPoint((seg[0]+seg[2]+seg[4])/3,(seg[1]+seg[3]+seg[5])/3).matrixTransform(el.getScreenCTM());
      return [pt.x,pt.y]}""")
    (p.touchscreen.tap if touch else p.mouse.click)(*data)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

with ThreadingHTTPServer(("127.0.0.1",0), partial(Quiet,directory=str(root))) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for mobile in (False, True):
        context=browser.new_context(viewport={'width':390 if mobile else 1280,'height':844 if mobile else 900},has_touch=mobile)
        p=context.new_page(); errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(f'http://127.0.0.1:{server.server_port}/');check(p)
        assert loc(p,'levelName').inner_text().startswith('梭鱼')
        loc(p,'helpBtn').click();assert loc(p,'help').is_visible();loc(p,'closeHelp').click()
        loc(p,'hint').click();click_face(p,9,mobile);assert loc(p,'steps').inner_text()=='01'
        loc(p,'hint').click();capture(p,'mobile' if mobile else 'desktop')
        check(p)
        if not mobile:
            loc(p,'undo').click();assert loc(p,'steps').inner_text()=='00'
            loc(p,'board').focus();p.keyboard.press('ArrowRight');p.keyboard.press('Enter')
            assert loc(p,'steps').inner_text()=='01';loc(p,'reset').click()
        p.reload(); assert loc(p,'steps').inner_text()==('01' if mobile else '00')
        if mobile:loc(p,'reset').click()
        for i,key in enumerate(('fish','sail','key')):
            p.locator(f'[data-level="{i}"]').click()
            c=json.loads((root/'examples'/(key+'.json')).read_text())
            for step in c['steps']:click_face(p,step['face'],mobile)
            assert '修复完成' in loc(p,'feedback').inner_text() and loc(p,'hint').is_disabled()
            if not mobile:
                with p.expect_download() as dl:loc(p,'download').click()
                assert json.loads(Path(dl.value.path()).read_text())==c
            loc(p,'replay').click()
            assert loc(p,'back').is_disabled()
            for _ in c['steps']:loc(p,'forward').click()
            assert loc(p,'forward').is_disabled()
            loc(p,'back').click();loc(p,'endReplay').click();assert loc(p,'steps').inner_text()==f"{len(c['steps']):02}"
            loc(p,'reset').click()
        p.locator('[data-level="0"]').click();click_face(p,0,mobile)
        assert '无法拨动' in loc(p,'feedback').inner_text()
        loc(p,'demo').click();loc(p,'forward').click();loc(p,'endReplay').click()
        assert loc(p,'steps').inner_text()=='00' and not errors
        print(f"{'mobile touch' if mobile else 'desktop mouse/keyboard'}: three restores, replay, illegal move, persistence, hint, no overflow or runtime errors, screenshot saved")
        context.close()
    print('Chromium',browser.version)
    browser.close()
