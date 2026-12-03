"""Operate the shipped file UI in desktop and touch viewports; render the actual print sheets."""
import json,os
from functools import partial
from threading import Thread
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
version=json.loads((ROOT/'project.json').read_text())['version'].lower()
E=ROOT/'evidence'/version
E.mkdir(exist_ok=True)
D=ROOT/'demo'
def fire(page,cmd):
    for i,a in enumerate(cmd):
        page.select_option('#act'+str(i),a)
    page.click('#go')
def pdf(page,fn):
    page.emulate_media(media='print')
    page.pdf(path=D/fn,print_background=True,prefer_css_page_size=True)
    page.emulate_media(media='screen')
class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietServer,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/index.html'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'))
    for label,w,h,touch in [('desktop',1440,900,False),('touch',390,844,True)]:
        page=browser.new_page(viewport={'width':w,'height':h},is_mobile=touch,has_touch=touch,reduced_motion='reduce')
        failures=[]
        page.on('pageerror',lambda ex:failures.append(str(ex)))
        page.goto(url)
        page.evaluate('document.fonts.ready')
        assert '雨棚之后' in page.locator('h1').first.inner_text()
        page.click('#hint')
        assert '推至转台' in page.locator('#notice').inner_text()
        for cmd in [('T','hold'),('flip','hold'),('C','hold')]:fire(page,cmd)
        assert '换景完成' in page.locator('#go').inner_text()
        page.select_option('#plot','crossing')
        for cmd in [('hold','C'),('hold','T'),('C','P'),('R','L')]:fire(page,cmd)
        assert '换景完成' in page.locator('#go').inner_text()
        page.select_option('#plot','lights-up')
        if label=='desktop':
            for name in ['half-turn','crossing','lights-up']:
                page.select_option('#plot',name)
                page.click('#reset')
                pdf(page,name+'-blank.pdf')
        fire(page,('C','hold'))
        assert '静默拍' in page.locator('#notice').inner_text() and page.locator('#count').inner_text()=='已发令 00 / 06 拍'
        cmds=json.loads((D/'lights-up.json').read_text())
        for command in cmds[:3]:fire(page,command)
        assert page.locator('#count').inner_text()=='已发令 03 / 06 拍'
        page.reload()
        assert page.locator('#count').inner_text()=='已发令 03 / 06 拍'
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.evaluate('window.scrollTo(0,0)')
        page.screenshot(path=E/(label+'.png'))
        if touch:
            page.click('#zoom')
            assert page.locator('#zoom').get_attribute('aria-pressed')=='true'
            assert page.locator('#map').evaluate('(e)=>e.scrollWidth>e.clientWidth')
            page.locator('#map').evaluate('(e)=>e.scrollLeft=e.scrollWidth')
            assert page.locator('#map').evaluate('(e)=>e.scrollLeft>0')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.screenshot(path=E/'touch-map-detail.png')
            page.click('#zoom')
            assert page.locator('#map').evaluate('(e)=>e.scrollLeft===0')

        page.click('#undo')
        assert page.locator('#count').inner_text()=='已发令 02 / 06 拍'
        for command in cmds[2:]:fire(page,command)
        assert '换景完成' in page.locator('#go').inner_text()
        with page.expect_download() as save:
            page.click('#save')
        assert json.loads(Path(save.value.path()).read_text())==cmds
        if label=='desktop':pdf(page,'lights-up-called.pdf')
        page.click('#reset')
        assert page.locator('#count').inner_text()=='已发令 00 / 06 拍'
        page.set_input_files('#upload',D/'lights-up.json')
        page.wait_for_function("document.querySelector('#notice').textContent.includes('导入验解通过')")
        page.set_input_files('#upload',{'name':'bad.json','mimeType':'application/json','buffer':b'[["C","hold"]]'})
        page.wait_for_function("document.querySelector('#notice').textContent.includes('导入失败')")
        assert page.locator('#count').inner_text()=='已发令 06 / 06 拍'
        assert not failures,failures
        print(label,w,h,'three scene wins, quiet rejection, rollback, reload, full export/import and invalid-file rollback; screenshot verified')
        page.close()
    browser.close()

server.shutdown()
