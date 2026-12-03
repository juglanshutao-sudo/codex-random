"""Capture both printed plates and exercise an edited recipe in a fresh browser."""
import argparse
import hashlib
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import shutil
import tempfile
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
from press_check import check_pdf

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--output', type=Path, required=True)
out = parser.parse_args().output
out.mkdir(parents=True, exist_ok=True)
def ready(page):
    page.wait_for_selector('#art[aria-busy="false"]', timeout=30000)
def fingerprint(page):
    ready(page)
    return hashlib.sha256(page.locator('#art').evaluate("c=>c.toDataURL()").encode()).hexdigest()
def save(page, control, path):
    with page.expect_download(timeout=120000) as d:
        page.locator('#'+control).click()
    d.value.save_as(path)
def result(path):
    with Image.open(path) as im:
        im.load()
        return {'size':im.size,'dpi':im.info.get('dpi'),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(QuietServer,directory=root)) as server, sync_playwright() as pw, tempfile.TemporaryDirectory(prefix='tide-proof-') as tmp:
    Thread(target=server.serve_forever, daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/index.html'
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1320,'height':940}, device_scale_factor=1, accept_downloads=True)
    page=ctx.new_page(); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url);ready(page)
    page.screenshot(path=out/'desktop.jpg', type='jpeg', quality=88)
    prints={}
    for idx, slug in [('front','I'),('back','II')]:
        page.locator('#'+idx).click();ready(page)
        save(page,'print',out/f'plate-{slug}.png');save(page,'proof',out/f'proof-{slug}.png')
        prints[slug]=result(out/f'plate-{slug}.png')
        assert prints[slug]['size']==(2400,1440) and abs(prints[slug]['dpi'][0]-304.8)<.1
        assert result(out/f'proof-{slug}.png')['size']==(1260,910)
    pdf=out/'press-pair.pdf'
    save(page,'press',pdf)
    press_original=check_pdf(pdf,[out/'plate-I.png',out/'plate-II.png'])
    page.locator('#front').click();first=fingerprint(page)
    page.get_by_role('button',name='使用贝白').click();changed=fingerprint(page);assert changed!=first
    last=page.locator('#gesture option').count()-1
    page.locator('#gesture').select_option(str(last));page.get_by_role('button',name='翻转这遍梳划').click()
    mirrored=fingerprint(page);assert changed!=mirrored
    page.get_by_role('button',name='翻转这遍梳划').click();assert fingerprint(page)==changed
    page.locator('#step').focus();page.keyboard.press('Home');assert '空槽' in page.locator('#readstep').inner_text(); assert fingerprint(page)!=changed
    page.keyboard.press('End');assert fingerprint(page)==changed
    save(page,'save',Path(tmp)/'replay.json');page.reload();assert fingerprint(page)==changed
    fresh=browser.new_context(viewport={'width':1320,'height':940});r=fresh.new_page();r.goto(url);assert fingerprint(r)==first
    r.locator('#load').set_input_files(Path(tmp)/'replay.json');r.wait_for_function("document.querySelector('#status').textContent.includes('已载入')");assert fingerprint(r)==changed
    save(r,'press',Path(tmp)/'updated.pdf')
    save(r,'print',Path(tmp)/'updated-front.png')
    press_reload=check_pdf(Path(tmp)/'updated.pdf',[Path(tmp)/'updated-front.png',out/'plate-II.png'])
    assert press_original['embedded_rasters'][0]['trim_rgb_sha256']!=press_reload['embedded_rasters'][0]['trim_rgb_sha256']
    bad=json.loads((Path(tmp)/'replay.json').read_text());bad['sheets'][0]['ops'][0]['r']=-1
    r.locator('#load').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':json.dumps(bad).encode()});r.wait_for_function("document.querySelector('#status').textContent.includes('无效配方')");assert fingerprint(r)==changed
    phone=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    m=phone.new_page();m.goto(url);m.locator('#back').tap();ready(m)
    m.screenshot(path=out/'mobile.jpg',type='jpeg',quality=88, full_page=True)
    assert m.evaluate('document.body.scrollWidth<=innerWidth')
    m.locator('#gesture').select_option(str(m.locator('#gesture option').count()-1));before=fingerprint(m);m.get_by_role('button',name='翻转这遍梳划').tap();assert fingerprint(m)!=before
    print(json.dumps({'chromium':browser.version,'geometry':'200 × 120 mm','prints':prints,'press_original':press_original,'press_reloaded_edit':press_reload,'draft':changed,'reopened':fingerprint(r),'page_errors':errors,'mobile_overflow':False,'invalid_recipe':'rejected; prior pixels retained'},ensure_ascii=False,indent=2))
    assert not errors
    browser.close()
