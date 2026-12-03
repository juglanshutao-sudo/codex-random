"""Drive the actual local game. Without --record this writes no project files."""
import argparse, json, tempfile
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from threading import Thread
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
args=argparse.ArgumentParser()
args.add_argument('--record',action='store_true')
record=args.parse_args().record
rows=[]
def shot(page,name):
    if record: page.screenshot(path=root/'evidence'/(name+'.png'),full_page=True)
def insert(page,code):
    page.locator('#clear').click()
    page.locator('#strip button').first.focus()
    for c in code:page.keyboard.press({'+':'1','.':'2','-':'3'}[c])
def complete(page):
    while not page.locator('#step').is_disabled():page.locator('#step').click()
    return page.locator('#report').inner_text()
def library(page,key):
    page.locator('#help').click()
    page.locator('#'+key).click()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:%s/index.html'%server.server_port
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    page=b.new_page(viewport={'width':1280,'height':830},device_scale_factor=1)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url)
    page.locator('#strip button').first.wait_for()
    shot(page,'desktop')
    page.locator('#run').click()
    page.wait_for_timeout(520)
    page.locator('#run').click()
    paused=page.locator('#targets').inner_text()
    page.wait_for_timeout(120)
    assert paused==page.locator('#targets').inner_text()
    page.locator('#run').click()
    page.wait_for_function("document.querySelector('#report').textContent.includes('暂未送达')",timeout=12000)
    rows.append({'route':1,'mode':'clock-pause-resume','report':page.locator('#report').inner_text()})
    assert '车已停准' in rows[-1]['report']
    for i,code in enumerate(['++--..','++.--..','++..--..']):
        page.locator('#levels button').nth(i).click()
        library(page,'bad')
        report=complete(page)
        assert '暂未送达' in report
        rows.append({'route':i+1,'case':'bad','report':report})
        insert(page,code);report=complete(page)
        assert '送达 ★★★' in report,report
        rows.append({'route':i+1,'case':'good','report':report})
        if i==1:shot(page,'arrival')
        if i<2:
            page.locator('#report .next').click()
            assert page.locator('#table').inner_text()==['07','09'][i]
    assert '9 / 9' in page.locator('#progress').inner_text()
    page.reload();assert '9 / 9' in page.locator('#progress').inner_text()
    library(page,'good')
    page.locator('#help').click()
    with page.expect_download() as dl:page.locator('#export').click()
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'score.json';dl.value.save_as(path)
        exported=json.loads(path.read_text());assert exported['level']==3
        page.locator('#import').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{}'})
        assert '无法读取' in page.locator('#fileMsg').inner_text()
        page.locator('#closeHelp').click();page.locator('#clear').click()
        page.locator('#help').click();page.locator('#import').set_input_files(path)
        assert '送达 ★★★' in complete(page)
    mob=b.new_page(viewport={'width':375,'height':812},has_touch=True,is_mobile=True,device_scale_factor=1,reduced_motion='reduce')
    mob.on('pageerror',lambda e:errors.append(str(e)));mob.goto(url)
    mob.locator('#clear').tap()
    for cmd in [1,1,-1,-1,0,0]:mob.locator('[data-cmd="%s"]'%cmd).tap()
    mob.locator('#strip button').nth(2).tap();mob.locator('[data-cmd="1"]').tap();mob.locator('#undo').tap()
    assert mob.locator('#strip button').nth(2).get_attribute('aria-label')=='第3拍 反推'
    mob.locator('#step').tap();mob.locator('#step').tap()
    assert not mob.evaluate("document.documentElement.scrollWidth>innerWidth")
    shot(mob,'mobile');report=complete(mob);assert '送达 ★★★' in report
    rows.append({'viewport':'375×812','touch':'edit, undo, step','report':report,'overflow':False})
    assert not errors,errors
    b.close()
print(json.dumps({'browser_errors':errors,'runs':rows},ensure_ascii=False,indent=2))
