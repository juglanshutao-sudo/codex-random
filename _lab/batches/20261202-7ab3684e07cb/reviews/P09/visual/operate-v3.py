from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import sys,json,io,wave
import numpy as np
from playwright.sync_api import sync_playwright
out=Path(__file__).resolve().parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=sys.argv[1]))
Thread(target=server.serve_forever,daemon=True).start()
def emit(**values):print(json.dumps(values,ensure_ascii=False),flush=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1024,'height':768})
    errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
    page.goto(f'http://127.0.0.1:{server.server_port}/')
    def current():return [page.locator('#turn').inner_text(),page.locator('.cell.ball').get_attribute('data-cell'),page.evaluate("document.activeElement.id||document.activeElement.tagName")]
    def download():
        with page.expect_download() as dl:page.click('#save')
        return json.loads(dl.value.path().read_bytes())
    def enter():page.keyboard.press('Enter')
    def compare(id):
        page.click('#compare');page.focus('#branch-'+id);enter()
    for cell in ['F2','F5','I5']:page.locator('[data-cell="'+cell+'"]').click()
    local=download();page.click('#replay')
    forward=[]
    for expected in ['F2','F5','I5']:
        enter();at=current();forward.append(at);assert at[1]==expected
    backward=[];page.focus('#prev')
    for expected in ['F5','F2','D4']:
        enter();at=current();backward.append(at);assert at[1]==expected
    emit(localKeyboardForward=forward,localKeyboardBack=backward)
    page.click('#compare');options=page.locator('.branchlist').inner_text()
    assert '最少 3 跳' in options and '本手无法进目标门' in options
    page.focus('#branch-B6');enter()
    assert page.locator('#fieldmode').inner_text()=='分支试演';dead=download()
    assert dead['actions']==[{'type':'jump','to':46}]
    assert page.locator('#returnRoute').is_enabled()
    page.click('#returnRoute');assert current()[0]=='FRAME 00 / 03' and download()==local
    page.click('#next');compare('F5');enter()
    assert current()[1]=='I5';page.click('#returnRoute');assert current()[1]=='F2'
    assert download()==local;page.click('#exit');assert current()[1]=='I5'
    emit(branchChoices=options,deadBranch=dead,liveRestore=current())
    # A losing imported source runs alongside a separate already-completed local game.
    page.set_viewport_size({'width':320,'height':568})
    raw={'format':'endline/1','id':'switchback','actions':[{'type':'jump','to':46}]}
    page.locator('#file').set_input_files({'name':'dead.json','mimeType':'application/json','buffer':json.dumps(raw).encode()})
    page.wait_for_selector('#compare');page.click('#compare')
    page.screenshot(path=out/'v3-mobile-options.png')
    page.focus('#branch-F2');enter()
    for xy in ['F5','I5']:
        enter();assert current()[1]==xy
    assert download()==local
    page.screenshot(path=out/'v3-mobile-winning-branch.png',full_page=True)
    page.click('#returnRoute');assert current()[1]=='D4' and download()==raw
    page.click('#next');assert current()[1]=='B6';page.click('#exit');assert current()[1]=='I5'
    page.reload();assert download()==local
    # Repeat predecessor bug on a new five-action imported head-to-head match.
    own={'format':'endline/1','id':'duel','actions':[{'type':'place','to':x} for x in [30,29,28,61]]+[{'type':'jump','to':27}]}
    page.locator('#file').set_input_files({'name':'five.json','mimeType':'application/json','buffer':json.dumps(own).encode()})
    page.wait_for_selector('#next');page.focus('#next');frames=[]
    for i in range(1,6):
        enter();at=current();frames.append(at);assert int(at[0].split()[1])==i
    page.focus('#prev');back=[]
    for i in reversed(range(5)):
        enter();at=current();back.append(at);assert int(at[0].split()[1])==i
    emit(importedKeyboardForward=frames,importedKeyboardBack=back,restoreAndReload=True,width=page.evaluate('document.documentElement.scrollWidth'),uncaught=errs)
    browser.close()
server.shutdown()
