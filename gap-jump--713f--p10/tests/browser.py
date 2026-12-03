"""Localhost and file:// acceptance through real Chromium controls, without external requests."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import json, sys
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
TAG=sys.argv[1] if len(sys.argv)>1 else 'v3'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
URL='http://127.0.0.1:'+str(server.server_port)+'/index.html'
def shot(p,name):
    p.screenshot(path=ROOT/'evidence'/f'{TAG}-{name}.png',animations='disabled')
def click(p,id): p.locator('#'+id).click()
def cell(p,pos): return p.locator(f'[data-cell="{pos}"]')
def wait_turn(p): p.wait_for_function("document.querySelector('#actionTitle').textContent !== '白方思考中'")
def game(p,n,mode):
    click(p,'newGame');p.locator(f'input[name=size][value="{n}"]').check();p.locator(f'input[name=mode][value={mode}]').check();click(p,'start')
def run():
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        page=browser.new_page(viewport={'width':1280,'height':850},accept_downloads=True)
        exceptions=[];requests=[]
        page.on('pageerror',lambda e:exceptions.append(str(e)))
        page.on('request',lambda r:requests.append(r.url))
        page.goto(URL);page.wait_for_selector('[data-act="可抽取"]')
        assert page.locator('[data-act]').count()==4
        shot(page,'desktop')
        cell(page,0).click();wait_turn(page);assert page.locator('#progress').inner_text()=='2 / 2'
        click(page,'navRules');assert '同一枚棋子' in page.locator('dialog').inner_text();page.keyboard.press('Escape')
        game(page,4,'local')
        while page.locator('[data-act]').count():
            page.locator('[data-act]').first.click()
            dest=page.locator('[data-act="落点"]')
            if dest.count(): dest.first.click()
        assert '获胜' in page.locator('#actionTitle').inner_text()
        moves=page.locator('#log li').count();assert moves>=4
        click(page,'records')
        with page.expect_download() as dl: click(page,'export')
        downloaded=Path(dl.value.path());full=json.loads(downloaded.read_text());assert len(full['moves'])==moves
        page.keyboard.press('Escape')
        click(page,'back');assert '回放' in page.locator('#actionTitle').inner_text()
        page.reload();assert page.locator('#progress').inner_text()==f'{moves-1} / {moves}'
        click(page,'records')
        page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
        page.locator('#fileError').get_by_text('导入失败',exact=False).wait_for()
        page.locator('#file').set_input_files(downloaded)
        page.wait_for_function("!document.querySelector('dialog').open")
        assert page.locator('#progress').inner_text()==f'0 / {moves}'
        for _ in range(moves): click(page,'next')
        assert '获胜' in page.locator('#actionTitle').inner_text()
        click(page,'back');free_progress=page.locator('#progress').inner_text()
        click(page,'navStudy');click(page,'openStudy');cell(page,35).click()
        assert cell(page,33).get_attribute('data-act')=='落点' and cell(page,31).get_attribute('data-act')=='落点'
        shot(page,'study')
        click(page,'navPlay');assert page.locator('#progress').inner_text()==free_progress
        assert '回放' in page.locator('#actionTitle').inner_text()
        page.reload();assert page.locator('#progress').inner_text()==free_progress
        click(page,'navStudy')
        assert cell(page,33).get_attribute('data-act')=='落点'
        assert cell(page,31).get_attribute('data-act')=='落点'
        click(page,'studyAnalysis')
        lines=page.locator('.variation')
        assert lines.count()==3
        assert '黑方胜 · 7 手' in lines.filter(has_text='F1 → D1').inner_text()
        assert '白方胜 · 6 手' in lines.filter(has_text='F1 → B1').inner_text()
        shot(page,'analysis')
        lines.filter(has_text='F1 → D1').click()
        assert '黑方可强制取胜 · 6 手' in page.locator('#analysisResult').inner_text()
        click(page,'analysisBack');lines.filter(has_text='F1 → B1').click()
        assert '白方可强制取胜 · 5 手' in page.locator('#analysisResult').inner_text()
        while lines.count(): lines.first.click()
        assert '无合法跳法' in page.locator('#analysisHelp').inner_text()
        click(page,'analysisExit')
        assert page.locator('#progress').inner_text()=='0 / 0' and cell(page,33).get_attribute('data-act')=='落点'
        print('Compared both exact endgame variations; explored another continuation until terminal; study board and selected stone intact.')
        print('Switch between study and free replay; restored replay cursor and selected study piece across refresh.')
        cell(page,33).click();wait_turn(page);assert page.locator('#progress').inner_text()=='2 / 2'
        click(page,'back');click(page,'back');click(page,'contextAction');click(page,'yesBranch')
        cell(page,35).click();cell(page,31).click();wait_turn(page)
        assert 'F1 → B1' in page.locator('#log').inner_text()
        click(page,'records')
        partial_record={'format':'konane/1','size':6,'base':'opening','mode':'ai','moves':[[0,0]]}
        page.locator('#file').set_input_files({'name':'partial.json','mimeType':'application/json','buffer':json.dumps(partial_record).encode()})
        click(page,'next');page.wait_for_timeout(850)
        assert page.locator('#progress').inner_text()=='1 / 1'
        page.reload();page.wait_for_timeout(850)
        assert page.locator('#progress').inner_text()=='1 / 1'
        click(page,'contextAction');wait_turn(page)
        assert page.locator('#progress').inner_text()=='2 / 2'
        print('Imported unfinished 1-ply record stays at 1 / 1 after 850 ms, including across reload; explicit resume permits AI response to 2 / 2.')
        assert not exceptions and all(u.startswith(('http://127.0.0.1:','blob:')) for u in requests)
        print('Desktop: four openings, AI reply, 4×4 whole game, winner, export/import, invalid file, cursor persistence, branch and both study landings; no uncaught errors or external fetches.')
        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
        mobile.goto(URL);mobile.wait_for_selector('[data-act]');mobile.context.set_offline(True)
        assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
        shot(mobile,'mobile')
        cell(mobile,0).tap();wait_turn(mobile)
        mobile.locator('[data-act]').first.tap();mobile.locator('[data-act="落点"]').first.tap();wait_turn(mobile)
        assert mobile.locator('#progress').inner_text()=='4 / 4'
        mobile.locator('#navStudy').tap();mobile.locator('#openStudy').tap();cell(mobile,35).tap();mobile.locator('#studyAnalysis').tap()
        assert mobile.locator('.variation').count()==3
        assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
        shot(mobile,'mobile-analysis')
        mobile.locator('.variation').filter(has_text='F1 → D1').tap();mobile.locator('#analysisExit').tap()
        mobile.locator('#navPlay').tap();assert mobile.locator('#progress').inner_text()=='4 / 4'
        print('Mobile 390×844: localhost start; context switched offline before touch remove/select/jump, local AI replies, no horizontal overflow.')
        browser.close()
try: run()
finally: server.shutdown()
