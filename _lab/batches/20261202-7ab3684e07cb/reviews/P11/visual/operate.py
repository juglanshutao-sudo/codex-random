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
    def get(s):return page.locator(s).inner_text()
    def save(sel):
        with page.expect_download() as dl:page.click(sel)
        return dl.value.path().read_bytes()
    page.click('#settings');page.fill('#count','6');page.fill('#length','5');page.fill('#pname','六卡五梭');page.click('#settingsform button')
    page.click('[data-tab="turn"]');page.select_option('#pickno','4');page.click('#fliprep')
    page.fill('#from','2');page.fill('#to','3');page.click('[data-pack="B"]')
    first=json.loads(save('#save'));afterFirst=[page.locator('#'+s).input_value() for s in ['from','to']]
    assert first['picks'][4]=='FBBFFF'
    # Put fourth card on B, then compare the same 2..3 pack in both directions.
    page.select_option('#cardno','3');page.click('[data-set="B"]')
    page.fill('#from','2');page.fill('#to','3');page.click('[data-pack="B"]')
    page.click('[data-pack="F"]');after=json.loads(save('#save'))
    emit(selectedPick=get('#readout'),intendedRange=[2,3],rangeAfterGroupEdit=afterFirst,expectedLastRow='FFFBFF',actualLastRow=after['picks'][4])
    page.screenshot(path=out/'pack-after-toggle.png',full_page=True)
    page.click('[data-tab="twist"]');emit(card4TwoRounds=page.locator('.stat b').all_text_contents())
    # Directly inspect a different second-round cell on the woven band.
    page.locator('#ribbon rect[data-pick="7"][data-card="2"]').click()
    emit(clickedCellPick=get('#readout'),card=page.locator('#cardno').input_value(),selmark=get('#selmark'))
    sheet=save('#export');assert '六卡五梭' in sheet.decode() and '<table' in sheet.decode()
    page.set_viewport_size({'width':320,'height':568});page.wait_for_timeout(190)
    page.screenshot(path=out/'mobile-custom.png',full_page=True)
    page.reload();assert get('#name')=='六卡五梭'
    page.click('#show-sheet');emit(worksheetTables=page.frame_locator('#sheetframe').locator('table').count(),width=page.evaluate('document.documentElement.scrollWidth'),pageErrors=errs)
    browser.close()
server.shutdown()
