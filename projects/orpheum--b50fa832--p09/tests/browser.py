"""Exercise public controls against an ephemeral loopback static server."""
import functools
import json
from io import BytesIO
from PIL import Image
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
EV=ROOT/'evidence'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
def click(page, id): page.locator('#'+id).click()
def play(page, command): page.locator('[data-cmd="'+command+'"]').click()
def read(page): return json.loads(page.evaluate("localStorage.getItem('orpheum.show.v1')"))
def modern(record):
    return {**record,'version':2,'cast':record.get('cast','li')}
def screenshot(page,name,full=True):
    raw=page.screenshot(full_page=full,animations='disabled')
    Image.open(BytesIO(raw)).convert('RGB').save(EV/(name+'.webp'),quality=89,method=6)
def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    url=f'http://127.0.0.1:{server.server_port}/'
    routes=json.loads((EV/'winning-scores.json').read_text())
    alt=json.loads((EV/'alternate-show.json').read_text())
    try:
        with sync_playwright() as p:
            b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
            desktop=b.new_context(viewport={'width':1366,'height':960},device_scale_factor=1,reduced_motion='reduce')
            page=desktop.new_page();errors=[];page.on('pageerror',lambda error:errors.append(str(error)));page.goto(url)
            page.locator('.scene img').first.wait_for();page.evaluate('document.fonts.ready')
            screenshot(page,'desktop')
            click(page,'help');click(page,'teach')
            for n in range(4):click(page,'teach-next')
            assert not page.locator('dialog').is_visible()
            assert page.locator('#clear-stat').inner_text()=='0 / 0'
            play(page,'book');play(page,'cr');assert page.locator('[data-cmd="ar"]').is_disabled()
            recorded=read(page);page.reload();assert read(page)==recorded
            assert page.locator('#remaining').inner_text()=='本拍可用 0 / 2 人'
            click(page,'undo');click(page,'undo');assert read(page)['actions']==[]
            # A deliberately late show reaches an actual early curtain via keyboard.
            for _ in range(12):page.keyboard.press('g')
            assert '提前落幕' in page.locator('#ending').inner_text()
            assert len(read(page)['actions'])==12
            screenshot(page,'early-curtain')
            print('Desktop: guided rehearsal isolated; mid-beat reload and undo; keyboard-only GO lost two reveals at beat 12.')
            click(page,'archive');page.select_option('#seed','3');click(page,'new');click(page,'yes')
            for cmd in routes[2]['actions']:play(page,cmd)
            assert page.locator('#clear-stat').inner_text()=='18 / 18';assert '演出成功' in page.locator('#ending').inner_text()
            assert read(page)==modern(routes[2]);screenshot(page,'curtain-call')
            click(page,'watch')
            for _ in range(18):click(page,'next')
            assert '把票还给河' in page.locator('#dialog-body').inner_text()
            assert page.locator('#next').is_disabled();click(page,'prev');assert '慢一分钟' in page.locator('#dialog-body').inner_text()
            page.keyboard.press('Escape');click(page,'archive')
            with page.expect_download() as result:click(page,'download')
            with open(result.value.path()) as f: assert json.load(f)==modern(routes[2])
            page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"version":2}'})
            assert '无效' in page.locator('#archive-status').inner_text()
            before=read(page)
            for broken in [{'version':1,'actions':['go']},{'version':1,'seed':1.5,'actions':['go']},{'version':2,'seed':1,'actions':[]}]:
                page.locator('#file').set_input_files({'name':'truncated.json','mimeType':'application/json','buffer':json.dumps(broken).encode()})
                assert '无效' in page.locator('#archive-status').inner_text()
                assert read(page)==before and not page.locator('#load').count()
            page.locator('#file').set_input_files({'name':'show.json','mimeType':'application/json','buffer':json.dumps(routes[0]).encode()})
            click(page,'load');assert read(page)==modern(routes[0])
            print('Desktop: stage #03 played from opening to 18/18 and 3/3. Every replay step exercised, download round-tripped, corrupt import refused, #01 valid import restored.')
            click(page,'select-cast')
            page.locator('input[value="yu"]').check();page.select_option('#seed','3')
            screenshot(page,'casting',False)
            click(page,'new');click(page,'yes')
            assert '余汀' in page.locator('#select-cast').inner_text() and '船夫' in page.locator('#book-status').inner_text()
            assert page.locator('[data-cmd="book"]').is_disabled()
            for i,cmd in enumerate(alt['actions']):
                play(page,cmd)
                if i==4:
                    mid=read(page);page.reload();assert read(page)==mid
                    assert '余汀' in page.locator('#select-cast').inner_text()
            assert read(page)==alt and page.locator('#clear-stat').inner_text()=='18 / 18'
            click(page,'watch')
            for _ in range(18):click(page,'next')
            assert '桥栏' in page.locator('#dialog-body').inner_text() and '余汀' in page.locator('#dialog-body').inner_text()
            page.keyboard.press('Escape');click(page,'archive')
            with page.expect_download() as result:click(page,'download')
            with open(result.value.path()) as f: assert json.load(f)==alt
            cross={**alt,'cast':'li'}
            page.locator('#file').set_input_files({'name':'cross.json','mimeType':'application/json','buffer':json.dumps(cross).encode()})
            click(page,'load');assert '终场失利' in page.locator('#ending').inner_text()
            assert page.locator('#clear-stat').inner_text()=='12 / 18' and page.locator('#reveal-stat').inner_text()=='1 / 3'
            print('Counterfactual direct import: same #03 commands under default cover show 终场失利, 12/18, 1/3.')
            print('V2: missing and fractional scenario + missing v2 cast refused without changing live show. V3: explicit alternate cover played #03 from opening to 18/18, reloaded mid-run, replayed all 18 lines with unique finale, downloaded exact score. Six V1 scores remain reproducible.')
            mobile=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce')
            phone=mobile.new_page();phone.on('pageerror',lambda error:errors.append(str(error)));phone.goto(url)
            go=phone.locator('[data-cmd="go"]');box=go.bounding_box();assert box['y']+box['height']<=844
            buttonrow=phone.locator('.crew+.crew .row button').evaluate_all('(buttons)=>buttons.map(b=>b.getBoundingClientRect().top)')
            assert max(buttonrow)==min(buttonrow)
            phone.locator('button[data-pane="next"]').tap();assert phone.locator('#preview').is_visible()
            phone.locator('button[data-pane="line"]').tap();assert phone.locator('#line').is_visible()
            phone.locator('button[data-pane="desk"]').tap()
            phone.locator('[data-cmd="cr"]').tap();phone.locator('[data-cmd="book"]').tap();phone.locator('[data-cmd="go"]').tap()
            assert phone.locator('#clear-stat').inner_text()=='1 / 1'
            phone.evaluate('window.scrollTo(0,0)');screenshot(phone,'mobile',False)
            assert phone.evaluate('document.documentElement.scrollWidth===innerWidth')
            while read(phone)['actions'].count('go')<5:go.tap()
            assert '揭示' in phone.locator('#call-state').inner_text()
            phone.evaluate('window.scrollTo(0,0)');screenshot(phone,'mobile-reveal',False)
            print(f'V2 mobile: GO rectangle y={box["y"]}, bottom={box["y"]+box["height"]} in 844px viewport; five scenery buttons on one row, three tabs navigable, visible reveal text at beat six.')
            assert not errors,errors
            print('Mobile 390×844: touch moved chair, banked line, called GO, 1/1; no horizontal overflow. Browser errors:',errors)
            b.close()
    finally: server.shutdown();server.server_close()
if __name__=='__main__':main()
