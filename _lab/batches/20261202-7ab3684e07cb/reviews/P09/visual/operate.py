"""Run with the frozen project path as argv[1]. Artifacts are beside this script."""
from collections import deque
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import json, sys, threading
from playwright.sync_api import sync_playwright

out=Path(__file__).resolve().parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=sys.argv[1]))
threading.Thread(target=server.serve_forever,daemon=True).start()
def solve(ball,bridges,team):
    q=deque([(ball,frozenset(bridges),[])])
    while q:
        ball,bridges,chain=q.popleft()
        for dest in [(x,y) for x in range(9) for y in range(7)]:
            X,Y=dest[0]-ball[0],dest[1]-ball[1]
            if dest in bridges or max(abs(X),abs(Y))<2 or (X and Y and abs(X)!=abs(Y)): continue
            dx,dy=(X>0)-(X<0),(Y>0)-(Y<0)
            mid={(ball[0]+dx*k,ball[1]+dy*k) for k in range(1,max(abs(X),abs(Y)))}
            if not mid<=bridges: continue
            path=chain+[dest]
            if dest[0]==team:return path
            if dest[0] not in (0,8):q.append((dest,bridges-mid,path))
    raise AssertionError('no path')
def coord(s):return ord(s[0])-65,int(s[1])-1
def name(cell):return chr(65+cell[0])+str(cell[1]+1)
def emit(**kwargs):print(json.dumps(kwargs,ensure_ascii=False),flush=True)
with sync_playwright() as pw:
    brow=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=brow.new_page(viewport={'width':1024,'height':768});errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{server.server_port}/');page.wait_for_selector('.cell.ball')
    status=lambda:page.locator('#status').inner_text()
    click=lambda s:page.locator('[data-cell="'+s+'"]').click()
    ctext=lambda s:page.locator(s).inner_text()
    chosen=page.locator('#chapterSelect option').evaluate_all('ops=>ops.map(o=>o.value)')
    for level in chosen:
        page.select_option('#chapterSelect',level)
        cur=coord(page.locator('.cell.ball').get_attribute('data-cell'))
        pieces=[coord(s) for s in page.locator('.cell.token').evaluate_all('bs=>bs.map(b=>b.dataset.cell)')]
        team=8 if '东' in ctext('#attack') else 0
        path=solve(cur,pieces,team)
        if level==chosen[0]:
            click('B6');emit(dead=status());assert '攻势结束' in status();page.click('#undo')
        for i,xy in enumerate(path):
            c=name(xy);prior=page.locator('.token').count()
            assert 'landing' in page.locator('[data-cell="'+c+'"]').get_attribute('class')
            click(c);assert page.locator('.token').count()<prior
            if i==0 and level==chosen[-1]:page.reload();assert page.locator('.cell.ball').get_attribute('data-cell')==c
        assert '进球' in status();emit(chapter=level,route=list(map(name,path)),verdict=status())
    page.screenshot(path=out/'desktop-win.png',full_page=True)
    page.click('#duel')
    for s in ('D4','C4','B4','H7'):
        if 'landing' in page.locator('[data-cell="'+s+'"]').get_attribute('class'):page.click('#placeMode')
        click(s)
    click('A4')
    assert '蓝方进球' in status();emit(ownGoal=status(),ledger=ctext('#log'))
    with page.expect_download() as dl:page.click('#save')
    rec=json.loads(dl.value.path().read_bytes());emit(export=rec);assert len(rec['actions'])==5
    page.click('#tactics')
    page.locator('#file').set_input_files({'name':'own.json','mimeType':'application/json','buffer':json.dumps(rec).encode()})
    page.wait_for_selector('#next');page.focus('#next')
    page.keyboard.press('Enter');key1=ctext('#turn')
    active=page.evaluate("document.activeElement.id||document.activeElement.tagName")
    page.keyboard.press('Enter');key2=ctext('#turn')
    page.keyboard.press('Tab');tab=page.evaluate("document.activeElement.id||document.activeElement.getAttribute('aria-label')")
    emit(replayFirstEnter=key1,controlAfterActivation=active,replaySecondEnter=key2,nextTab=tab)
    for i in range(4):page.click('#next')
    assert '蓝方进球' in status()
    page.click('#exit');assert ctext('#title')=='终场绕行'
    page.set_viewport_size({'width':320,'height':568});page.select_option('#chapterSelect',chosen[0])
    page.click('#restart');page.click('#resetConfirm');page.click('#rules');assert page.locator('dialog').is_visible()
    page.keyboard.press('Escape');click('F2');click('F5');click('I5')
    page.screenshot(path=out/'mobile-win.png',full_page=True)
    emit(mobileWidth=page.evaluate('innerWidth'),scrollWidth=page.evaluate('document.documentElement.scrollWidth'),goal=status(),pageErrors=errors)
    assert not errors
    brow.close()
server.shutdown()
