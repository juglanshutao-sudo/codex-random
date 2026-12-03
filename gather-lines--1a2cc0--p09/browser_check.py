"""Drive the actual offline page and capture post-action screenshots. Optional QA script."""
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
import json,os
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
root=Path(__file__).resolve().parent
out=Path(os.environ.get('GATHER_SHOTS',root/'evidence'));out.mkdir(parents=True,exist_ok=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/index.html"
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1280,'height':920},device_scale_factor=1)
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url)
    assert page.locator('#board button').count()==64
    page.locator('[data-cell=b8]').click()
    page.get_by_role('button',name='南 2',exact=True).click()
    assert 'b6' in page.locator('#lensText').inner_text()
    page.screenshot(path=out/'v1-desktop.png')
    page.locator('[data-cell=b6]').click()
    page.wait_for_function("document.querySelector('#cursor').textContent==='2 / 2'")
    page.locator('#prev').click()
    assert page.locator('#cursor').inner_text()=='1 / 2'
    page.locator('#live').click()
    with page.expect_download() as dl: page.locator('#save').click()
    with TemporaryDirectory() as directory:
        archive=Path(directory)/'game.json';dl.value.save_as(archive)
        assert len(json.loads(archive.read_text())['moves'])==2
        page.locator('#file').set_input_files(str(archive))
        page.wait_for_function("document.querySelector('#mode').value==='local'")
    for opening,src,dst,win in [('gift','e4','c4','朱砂胜'),('double','f2','c2','玄青胜'),('bridge','e3','c3','玄青胜')]:
        page.locator('#setup').select_option(opening)
        page.locator('[data-cell='+src+']').click()
        page.locator('[data-cell='+dst+']').click()
        assert page.locator('#turnHeading').inner_text()==win
    page.locator('#prev').click();page.locator('#next').click()
    page.locator('#file').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':b'{"format":"gather-lines/1","setup":"gift","moves":["a1-a8"]}'})
    page.wait_for_function("document.querySelector('#notice').textContent.includes('非法着')")
    assert page.locator('#setup').input_value()=='bridge'
    page.locator('#rulesBtn').click();page.keyboard.press('Escape')
    page.locator('#restart').click();page.locator('[data-cell=e3]').focus();page.keyboard.press('Enter')
    page.keyboard.press('ArrowLeft');page.keyboard.press('ArrowLeft');page.keyboard.press('Enter')
    assert page.locator('#turnHeading').inner_text()=='玄青胜'
    mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    mobile.on('pageerror',lambda e:errors.append(str(e)))
    mobile.goto(url)
    mobile.locator('#setup').select_option('double')
    mobile.locator('#showGroups').tap()
    mobile.locator('[data-cell=f2]').tap()
    mobile.get_by_role('button',name='西 3',exact=True).tap()
    assert '可吃 c2' in mobile.locator('#lensText').inner_text()
    mobile.evaluate("scrollTo(0,0)"); mobile.screenshot(path=out/'v1-mobile.png',full_page=True)
    mobile.locator('[data-cell=c2]').tap()
    assert mobile.locator('#turnHeading').inner_text()=='玄青胜'
    assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
    assert not errors,errors
    browser.close()
server.shutdown()
print('Desktop and mobile UI: standard first move + computer reply, history, download and import, invalid file with preserved state, all three authored endings, keyboard-only win, touch win, zero horizontal overflow and no page errors.')
