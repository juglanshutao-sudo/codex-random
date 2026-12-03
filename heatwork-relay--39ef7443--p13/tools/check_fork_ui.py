"""Check a live but doomed branch, its later loss, and a playable what-if."""
import argparse
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--output',required=True,type=Path)
out=parser.parse_args().output
out.mkdir(parents=True,exist_ok=True)
class QuietHTTP(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHTTP,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
report={}
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for name,w,h in [('desktop',1280,850),('mobile',375,667)]:
        mobile=name=='mobile'
        page=browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=mobile,has_touch=mobile)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        def click(sel):
            loc=page.locator(sel)
            loc.tap() if mobile else loc.click()
        def turn(m):
            click('#swap'+m[0]);click('[data-sale="'+m[1]+'"]')
        page.locator('#book').select_option('slow-release')
        for m in ['L-','LB','RD','L-']:
            turn(m)
        click('#hint')
        hint=page.locator('#message').inner_text()
        assert '第 3 拍' in hint
        click('#message button')
        assert '第 3 拍' in page.locator('#dialog-title').inner_text()
        cards=page.locator('.fork-cards').inner_text()
        assert '霁蓝罐以 0 点补入架 III' in cards and '队首霁蓝罐仍在候补' in cards
        assert page.locator('#fork-frame').inner_text().startswith('第 03 / 07 拍')
        # Chromium briefly paints the native tap feedback over the opening dialog.
        page.wait_for_timeout(400)
        page.screenshot(path=out/(name+'-fork.png'))
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        click('#fork-prev')
        assert '分岔前' in page.locator('#fork-frame').inner_text()
        assert page.locator('#fork-prev').is_disabled()
        frames=[]
        while not page.locator('#fork-next').is_disabled():
            click('#fork-next');frames.append(page.locator('#fork-frame').inner_text())
        assert '本班齐单' in frames[-1]
        click('#close');click('#record')
        doomed='HR1/slow-release/L-/LB/RD/L-'
        assert page.locator('#code').input_value()==doomed
        click('#close')
        click('#undo')
        turn('R-')
        assert '本班失约' in page.locator('#decision').inner_text()
        click('#inspect-loss')
        assert '第 3 拍' in page.locator('#dialog-title').inner_text()
        click('#close')
        click('#retry');click('#undo')
        for m in ['R-','LA','LC','LD','LE']:
            turn(m)
        assert '本班齐单' in page.locator('#decision').inner_text()
        click('#record')
        assert page.locator('#code').input_value()=='HR1/slow-release/L-/LB/R-/LA/LC/LD/LE'
        page.locator('#code').fill(doomed);click('#load')
        click('#hint');click('#message button')
        assert '第 3 拍' in page.locator('#dialog-title').inner_text()
        assert not errors
        report[name]=dict(hint=hint,branches=cards,frames=frames,reimported=doomed,js_errors=errors)
        page.close()
    report['chromium']=browser.version
    browser.close()
server.shutdown()
server.server_close()
(out/'fork-ui.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('Verified desktop and mobile forks, preservation, overfire, undo and winning counterfactual.')
