"""Run real HTTP/Chromium games with native buttons and verify the saved replay."""
import functools, http.server, json, os, pathlib, shutil, threading
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
handler = functools.partial(Quiet,directory=str(ROOT))
with http.server.ThreadingHTTPServer(('127.0.0.1',0),handler) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    url=f'http://127.0.0.1:{server.server_port}/'
    evidence=ROOT/'evidence'
    events=[]
    page=browser.new_page(viewport={'width':1280,'height':860},device_scale_factor=1)
    page.on('pageerror',lambda e:events.append(str(e)))
    page.goto(url);page.locator('#who').wait_for()
    def act(a,b):
        if a>=0:page.locator(f'[data-point="{a}"]').click()
        page.locator(f'[data-point="{b}"]').click()
    def start(s,side=None):
        page.locator('#newgame').click();page.locator('#scenario').select_option(s)
        if side is not None:page.locator('#side').select_option(str(side))
        page.locator('#begin').click()
    page.locator('[data-point="12"]').focus()
    page.keyboard.press('ArrowLeft');page.keyboard.press('Enter')
    page.wait_for_function("document.querySelector('#board-state').innerText.includes('第 2 手')")
    assert page.locator('#reserve').inner_text()=='19 / 20'
    print('Standard opening via keyboard and computer tiger reply passed')
    start('free',2)
    page.wait_for_function("document.querySelector('#board-state').innerText.includes('第 1 手')")
    assert page.locator('#who').inner_text()=='山虎回合'
    print('Computer goat opens when player chooses tigers')
    start('free',0)
    proof=page.evaluate("TerraceStudies.lock.prefix")
    for a,b in proof[:18]:act(a,b)
    disc=page.locator('.point .piece').first.bounding_box()
    assert abs(disc['width']-disc['height'])<1
    page.screenshot(path=evidence/'desktop.png')
    for a,b in proof[18:]:act(a,b)
    assert '移动阶段' in page.locator('#board-state').inner_text()
    assert page.locator('#reserve').inner_text()=='0 / 20'
    act(17,16)
    assert page.locator('#who').inner_text()=='山羊胜'
    assert page.locator('#trapped').inner_text()=='4 / 4'
    page.locator('#replay').click();assert page.evaluate("document.activeElement.id")=='scrub'
    page.locator('#prev').click()
    assert page.locator('#who').inner_text()=='山羊回合'
    page.locator('#scrub').fill('0')
    assert page.locator('#reserve').inner_text()=='20 / 20'
    page.locator('#live').click();assert page.evaluate("document.activeElement.id")=='replay'
    page.reload()
    assert page.locator('#who').inner_text()=='山羊胜'
    print('Forty-one human moves, transition, trap, replay first/previous and reload passed')
    start('leap');assert '直线跳过一只羊' in page.locator('#instruction').inner_text()
    act(15,5)
    assert page.locator('#who').inner_text()=='山虎胜'
    assert page.locator('#taken').inner_text()=='5 / 5'
    page.locator('#next-study').click()
    assert '封山' in page.locator('#stage-name').inner_text()
    act(17,16);page.locator('#next-study').click()
    assert '双关' in page.locator('#stage-name').inner_text()
    act(20,15)
    page.wait_for_function("document.querySelector('#board-state').innerText.includes('第 2 手')")
    moves=page.evaluate("""() => {let f=TerraceStudies.fork;let s=Terrace.restore(Terrace.initial(),f.prefix).at(-1);
          let game=JSON.parse(localStorage.getItem('terrace-herd-v1'));
          s=Terrace.restore(s,game.records).at(-1);
          return Terrace.moves(s).filter(m=>m.over>=0)}""")
    act(moves[0]['from'],moves[0]['to'])
    assert page.locator('#who').inner_text()=='山虎胜'
    print('All three original studies solved through the board, next-study navigation passed')
    page.locator('#next-study').click()
    assert '岔口' in page.locator('#stage-name').inner_text()
    saved=page.evaluate("localStorage.getItem('terrace-herd-v1')")
    page.locator('#guide-open').click()
    assert page.evaluate('document.activeElement.id')=='guide-first'
    first=page.locator('#guide-first')
    good=first.input_value()
    assert first.locator('option').count()==5
    other=next(o.get_attribute('value') for o in first.locator('option').all() if o.get_attribute('value')!=good)
    first.select_option(other)
    assert '所选应手后没有一步胜着' in page.locator('#guide-summary').inner_text()
    page.locator('#guide-next').click()
    assert page.locator('#guide-count').inner_text()=='第 2 / 2 手'
    first.select_option(good)
    assert page.locator('#guide-reply option').count()==10
    page.locator('#guide-reply').select_option(index=2)
    assert '第 2 / 3 手' in page.locator('#guide-count').inner_text()
    page.screenshot(path=evidence/'study-variations.png',full_page=True)
    page.locator('#guide-next').click()
    assert page.locator('#who').inner_text()=='山虎胜'
    assert saved==page.evaluate("localStorage.getItem('terrace-herd-v1')")
    page.locator('#guide-exit').click()
    assert page.evaluate('document.activeElement.id')=='guide-open'
    assert '第 0 手' in page.locator('#board-state').inner_text()
    act(17,12)
    page.wait_for_function("document.querySelector('#board-state').innerText.includes('第 2 手')")
    oracle=json.loads((evidence/'oracle.json').read_text())['studies']['branch']
    defense=page.evaluate("JSON.parse(localStorage.getItem('terrace-herd-v1')).records.at(-1)")
    winning=next(row['winning_replies'][0] for row in oracle['defenses'] if row['defense']==defense)
    act(*winning)
    assert page.locator('#who').inner_text()=='山虎胜'
    print('Fourth study: 5 candidate first moves, bad branch and saving defence, 10 responses to the winning line, winning preview, live state unchanged, played to win')
    start('free',1)
    for i in range(12):
        loser=page.evaluate("""() => {
          let a=JSON.parse(localStorage.getItem('terrace-herd-v1'));
          let s=Terrace.restore(Terrace.initial(),a.records).at(-1);
          return Terrace.moves(s).sort((a,b)=>Terrace.pressure(Terrace.next(s,b)).leaps-Terrace.pressure(Terrace.next(s,a)).leaps)[0].to;
        }""")
        act(-1,loser)
        page.wait_for_function("document.querySelector('#actor').innerText !== '电脑执虎'")
        if page.locator('#who').inner_text()=='山虎胜':break
    assert page.locator('#actor').inner_text()=='电脑获胜'
    print('Reachable computer win after deliberately exposed goats')
    phone=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    phone.goto(url);phone.locator('[data-point="12"]').tap()
    phone.wait_for_function("document.querySelector('#board-state').innerText.includes('第 2 手')")
    phone.screenshot(path=evidence/'mobile.png',full_page=True)
    assert phone.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    phone.locator('#rules').tap();assert phone.locator('dialog').is_visible();phone.locator('.close').tap()
    phone.locator('#newgame').tap()
    phone.locator('#scenario').select_option('fork');phone.locator('#begin').tap()
    phone.locator('#guide-open').tap()
    assert phone.locator('#guide-reply option').count()==13
    phone.locator('#guide-reply').select_option(index=5)
    phone.locator('#guide-next').tap()
    assert phone.locator('#who').inner_text()=='山虎胜'
    assert phone.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    phone.locator('#guide-exit').tap()
    assert '第 0 手' in phone.locator('#board-state').inner_text()
    assert not events,events
    print('390px touch placement, opponent response, rules dialog; no horizontal overflow or desktop page errors')
    browser.close();server.shutdown()
