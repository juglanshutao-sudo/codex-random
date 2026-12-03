from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import sys,json,re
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
    assert afterFirst==['2','3'] and after['picks'][4]=='FFFBFF'
    assert '卡 4 B' in get('#readout'),get('#readout')
    page.screenshot(path=out/'v3-desktop-group.png',full_page=True)
    page.click('[data-tab="twist"]');stats=page.locator('.stat b').all_text_contents()
    assert stats==['+3','4','+6','7'];emit(card4TwoRounds=stats)
    sheet=save('#export')
    page.click('#show-sheet')
    rows=page.frame_locator('#sheetframe').locator('table').nth(1).locator('tbody tr')
    assert rows.count()==5
    expected=rows.nth(4).locator('td').first.inner_text()
    assert '卡 4 B' in expected and expected in sheet.decode()
    emit(worksheetFifthRow=expected);page.click('#close')
    page.click('#weave');assert get('#done')=='0' and page.locator('#prevwork').is_disabled()
    page.focus('#nextwork')
    for _ in range(7):page.keyboard.press('Enter')
    page.click('#prevwork');assert get('#done')=='6'
    assert get('.work-round')=='第 2 轮 · 第 02 梭'
    book=save('#bookmark');(out/'v3-six-picks.progress.json').write_bytes(book)
    record=json.loads(book)
    assert record['format']=='four-hole-progress/1' and record['done']==6 and record['project']==after
    page.reload();page.click('#weave');assert get('#done')=='6'
    mobile=browser.new_page(viewport={'width':320,'height':650})
    mobile.on('pageerror',lambda error:errs.append(str(error)))
    mobile.goto(f'http://127.0.0.1:{server.server_port}/')
    def loadfile(doc):
        mobile.locator('#file').set_input_files({'name':'six-picks.progress.json','mimeType':'application/json','buffer':doc})
    loadfile(book);mobile.wait_for_selector('#done')
    assert mobile.locator('#done').inner_text()=='6' and mobile.locator('.work-round').inner_text()=='第 2 轮 · 第 02 梭'
    mobile.focus('#nextwork')
    for _ in range(4):mobile.keyboard.press('Enter')
    assert mobile.locator('#done').inner_text()=='10' and mobile.locator('.work-round').inner_text()=='第 3 轮 · 第 01 梭'
    mobile.click('.work-reader summary')
    cards=mobile.locator('.work-reader li').all_text_contents()
    # Derive each expected hole and net turn independently from the flat 11-row score.
    for i,c in enumerate(after['cards']):
        turns=[after['picks'][k%5][i] for k in range(11)]
        prior=sum(1 if direction=='F' else -1 for direction in turns[:-1])
        ending=prior+(1 if turns[-1]=='F' else -1)
        hole='ABCD'[(c['start']-prior+(turns[-1]=='B'))%4]
        assert '表孔 '+hole in cards[i] and re.search('净转 '+re.escape(f'{ending:+d}')+r'($| ·)',cards[i])
        assert ('换向' in cards[i])==(turns[-1]!=turns[-2])
    mobile.screenshot(path=out/'v3-mobile-follow.png')
    size=mobile.evaluate("(()=>{const d=document.querySelector('dialog');return {page:document.documentElement.scrollWidth,modal:d.scrollWidth,usable:d.clientWidth}})()")
    assert size['page']==320 and size['usable']==size['modal'] and not errs
    mobile.click('#close')
    invalid={**record,'done':-2};loadfile(json.dumps(invalid).encode())
    mobile.wait_for_function("document.querySelector('#status').textContent.includes('打开失败')")
    mobile.click('#weave');assert mobile.locator('#done').inner_text()=='10'
    emit(completedBeforeSave=record['done'],newWindowInitial=6,afterResume=mobile.locator('.work-round').inner_text(),cardsAfterEleventh=cards,width=size,invalidPreserved=10,errors=errs)
    browser.close()
server.shutdown()
