"""Run from the project directory; historical V1 reproduction or current interaction checks."""
import base64
import json
import os
from pathlib import Path
import functools
import threading
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
sample=json.loads((root/'examples/match.json').read_text())
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
def record(page,key='missing-six.match.v1'):
    return page.evaluate('(key)=>JSON.parse(localStorage.getItem(key))',key)
def opening(page):
    page.goto(url)
    page.evaluate('(a)=>{window.faces=a;crypto.getRandomValues=w=>{w[0]=window.faces.shift()-1;return w}}',[m[0] for m in sample['moves'][:6]])
    for roll,src,dst in sample['moves'][:5]:
        page.click('#roll');page.click('[data-pos="%s"]'%src);page.click('[data-pos="%s"]'%dst)
    page.click('#roll')
    assert record(page)['pending']==4
    page.click('[data-pos="22"]');page.click('[data-pos="17"]')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1200,'height':900},permissions=['clipboard-read','clipboard-write'])
    opening(page)
    if os.environ.get('V1_REPRO'):
        assert record(page)['moves'][-1]==[4,22,17]
        print('V1 reproduced via five played moves: C5 then C4 immediately commits [4,22,17] and removes white 3; '+page.locator('#counter').inner_text())
    else:
        page.set_default_timeout(5000)
        assert page.locator('#switch-piece').is_visible()
        assert record(page)['moves']==sample['moves'][:5]
        page.screenshot(path=str(root/'evidence/intent.png'))
        page.keyboard.press('Escape')
        assert record(page)['moves']==sample['moves'][:5]
        page.focus('[data-pos="22"]');page.keyboard.press('ArrowUp');page.keyboard.press('Enter')
        assert page.locator(':focus').get_attribute('id')=='switch-piece'
        page.keyboard.press('Enter')
        assert page.locator('.cell.selected').get_attribute('data-pos')=='17'
        page.reload()
        assert page.locator('.cell.selected').get_attribute('data-pos')=='17'
        assert record(page)['pending']==4 and len(record(page)['moves'])==5
        page.click('[data-pos="11"]');page.reload()
        assert record(page)['moves']==sample['moves'][:6]
        print('V2 keyboard: cancel, switch C5→C4, reload selected 3 and die 4, then C4→B3. Both pieces survived the selection.')
        phone=browser.new_page(viewport={'width':375,'height':812},has_touch=True,is_mobile=True)
        phone.set_default_timeout(5000)
        opening(phone)
        phone.tap('#take-piece');phone.reload()
        captured=record(phone)
        assert captured['moves'][-1]==[4,22,17]
        assert phone.locator('[data-pos="17"] .token').inner_text()=='5'
        assert phone.locator('.token.b').all_inner_texts().count('3')==0
        print('V2 touch: explicitly confirmed self-capture, reloaded 6th move [4,22,17] and absence of white 3.')
        page.click('#tab-replay');page.click('#exchange');page.click('#sample');page.locator('dialog').wait_for(state='hidden')
        assert page.locator('#fork').is_disabled()
        page.click('[data-jump="5"]');page.click('#fork')
        assert record(page,'missing-six.branch.v1')['source']==sample
        assert '原谱骰 4' in page.locator('#roll').inner_text()
        page.click('#roll');page.click('[data-pos="22"]');page.click('[data-pos="17"]');page.click('#take-piece')
        assert '收己3' in page.locator('.slip.line').inner_text()
        assert 'C4 → B3' in page.locator('.slip.base').inner_text()
        assert '离场' in page.locator('.odds-diffs').inner_text()
        page.screenshot(path=str(root/'evidence/branch.png'))
        page.click('#roll');page.reload()
        fork=record(page,'missing-six.branch.v1')
        assert fork==json.loads((root/'examples/variation.json').read_text())
        assert page.locator('#board-title').inner_text()=='变例棋盘'
        assert record(page)['moves']==sample['moves'][:6]
        page.click('#exchange');page.click('#copy')
        link=page.evaluate('navigator.clipboard.readText()')
        fresh=browser.new_page()
        fresh.goto(link)
        assert fresh.locator('#board-title').inner_text()=='变例棋盘'
        assert record(fresh,'missing-six.branch.v1')==fork
        assert record(fresh) is None
        with page.expect_download() as download:page.click('#download')
        assert json.loads(Path(download.value.path()).read_text())==fork
        page.click('#close');page.click('#base')
        assert page.locator('#counter').inner_text()=='PLY 06'
        assert page.locator('[data-pos="11"] .token').inner_text()=='3'
        page.click('#tab-branch')
        phone.click('#tab-replay');phone.click('#exchange')
        phone.locator('#file').set_input_files(download.value.path());phone.locator('dialog').wait_for(state='hidden')
        assert phone.locator('#board-title').inner_text()=='变例棋盘'
        assert record(phone)==captured
        phone.screenshot(path=str(root/'evidence/branch-mobile.png'),full_page=True)
        assert phone.evaluate('document.documentElement.scrollWidth===innerWidth')
        phone.tap('[data-piece="5"]')
        dest=phone.locator('.cell.target').first
        dest.tap()
        if phone.locator('#take-piece').is_visible():phone.tap('#take-piece')
        assert len(record(phone,'missing-six.branch.v1')['line']['moves'])==7
        phone.select_option('#compare-ply','6')
        assert 'C5 → C4' in phone.locator('.slip.line').inner_text()
        phone.click('#base');phone.click('[data-jump="1"]');phone.click('#fork')
        assert phone.locator('#keep').is_visible();phone.tap('#keep')
        assert len(record(phone,'missing-six.branch.v1')['line']['moves'])==7
        phone.click('#exchange');bad={**fork,'line':{**fork['line'],'pending':3}}
        phone.fill('#code',json.dumps(bad));phone.click('#decode')
        assert '来源' in phone.locator('#feedback').inner_text()
        phone.click('#close')
        phone.evaluate('()=>{crypto.getRandomValues=w=>{w[0]=2;return w}}')
        for _ in range(90):
            if phone.locator('#view').is_visible():break
            if phone.locator('#roll').is_visible():phone.tap('#roll')
            phone.locator('[data-piece]').first.tap()
            phone.locator('.cell.target').last.tap()
            if phone.locator('#take-piece').is_visible():phone.tap('#take-piece')
        assert '获胜' in phone.locator('#action h2').inner_text()
        taken=record(phone,'missing-six.branch.v1')
        assert taken['source']==sample and record(phone)==captured
        phone.reload()
        assert '获胜' in phone.locator('#action h2').inner_text()
        print('Downloaded and shared-URL variation both resumed at source roll 6. Played imported line to terminal ply',len(taken['line']['moves']),'with original transcript intact.')
        main=browser.new_page()
        main.goto(url);main.click('#tab-replay');main.click('#fork');main.click('#roll')
        assert '新骰' in main.locator('#action p').inner_text()
        recorded=record(main,'missing-six.branch.v1')['line']['pending']
        main.reload()
        assert record(main,'missing-six.branch.v1')['line']['pending']==recorded
        main.click('#tab-play')
        assert main.locator('#counter').inner_text()=='TURN 01' and main.locator('#roll').is_visible()
        print('V3: terminal fork unavailable; forked at ply 5, used source roll 4, compared original C4→B3 vs own C5→C4 and face chances.')
        print('Reloaded pending source roll 6, reopened original position, exported full variation and imported from file on touch device; continued and compared an earlier ply.')
        print('Opening branch used fresh dice after source exhaustion. Main game remained intact. Cancelled overwrite and rejected forged die provenance.')
    browser.close()
server.shutdown()
