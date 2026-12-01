"""Drive the released interface in Chromium. Optional development dependencies: Playwright + Chromium."""
import json
import os
from functools import partial
from threading import Thread
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{server.server_port}/index.html'
STORE = 'button-escrow.v1'
def capture(page, name):
    page.screenshot(path=ROOT/'evidence'/name, full_page=True)

with sync_playwright() as browser_api:
    browser = browser_api.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'), args=['--no-sandbox'])
    desk = browser.new_page(viewport={'width':1280,'height':850}, device_scale_factor=1)
    errors=[]
    desk.on('pageerror',lambda e:errors.append(str(e)))
    desk.goto(URL)
    desk.locator('#take').wait_for()
    assert desk.locator('#take-detail').inner_text()=='−1 point for you'
    capture(desk,'desktop.png')
    desk.locator('#rules').focus()
    desk.keyboard.press('Enter')
    assert desk.locator('dialog').is_visible()
    desk.keyboard.press('Escape')
    desk.locator('#manifest summary').click()
    assert desk.locator('#manifest tbody tr').count()==7
    desk.locator('#manifest summary').click()
    desk.locator('#pass').click()
    assert desk.locator('#take').is_disabled()
    desk.reload()
    desk.wait_for_function("document.querySelector('#take').disabled === false")
    saved=desk.evaluate("(key)=>JSON.parse(localStorage.getItem(key))", STORE)
    assert len(saved['moves'])==2
    desk.locator('#ledger summary').click()
    desk.locator('#review').click()
    assert desk.locator('#frame').inner_text()=='Move 0 / 2'
    assert 'preserved the best' in desk.locator('#analysis-text').inner_text()
    assert desk.locator('#analysis-body tr').all_text_contents()==['Take−1+6','Pass · played0+8']
    desk.locator('#forward').click()
    assert desk.locator('#buttons').get_attribute('aria-label')=='Buttons in pot: 1 coral, 1 cobalt, 2 pearl, 1 brass'
    desk.locator('#live').click()
    assert desk.locator('#move-count').inner_text()=='2 moves'
    desk.locator('#ledger summary').click()
    while not desk.locator('#new').is_visible():
        desk.wait_for_function("!document.querySelector('#take').disabled || !document.querySelector('#end-actions').hidden")
        if not desk.locator('#new').is_visible():
            desk.locator('#take').click()
    assert desk.locator('#pot-title').inner_text() in ['You win!','Rival wins','A draw']
    capture(desk,'settlement.png')
    settlement=desk.locator('#pot-title').inner_text()
    desk.locator('#finish-review').click()
    assert desk.locator('#frame').inner_text().startswith('Move 0')
    capture(desk,'review.png')
    desk.locator('#live').click()
    record=desk.evaluate("(key)=>JSON.parse(localStorage.getItem(key))", STORE)
    desk.reload()
    assert desk.locator('#new').is_visible()
    desk.locator('#retry').click()
    assert desk.locator('#lot-number').inner_text().lower()=='lot 01 / 07'
    desk.evaluate("(k)=>localStorage.setItem(k,'{broken')",STORE)
    desk.reload()
    assert desk.locator('#notice').is_visible() and desk.locator('#take').is_enabled()

    mobile=browser.new_page(viewport={'width':375,'height':812},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce')
    mobile.goto(URL)
    assert mobile.evaluate('document.documentElement.scrollWidth === innerWidth')
    capture(mobile,'mobile.png')
    mobile.locator('#rules').tap()
    assert mobile.locator('dialog').is_visible()
    mobile.locator('#got-it').tap()
    mobile.locator('#pass').tap()
    mobile.wait_for_function("!document.querySelector('#take').disabled")
    assert mobile.locator('#move-count').inner_text()=='2 moves'
    mobile.set_viewport_size({'width':320,'height':700})
    # Open a recorded four-color position with both actions available to the human.
    mobile.evaluate("(k)=>localStorage.setItem(k,JSON.stringify({version:1,seed:1921,moves:['pass','pass']}))",STORE)
    mobile.reload()
    assert mobile.locator('.token-stack').count()==4
    assert mobile.evaluate('document.documentElement.scrollWidth === innerWidth')
    size=mobile.locator('.mathead').evaluate("e=>getComputedStyle(e).fontSize")
    assert size=='12px'
    terminal={}
    for id_,actions,outcome in [(3,['pass','take','take','pass','take','take','take','pass','pass','take','take'],'Rival wins'),(16,['pass','take','take','pass','take','pass','take','take','take','take'],'A draw')]:
        desk.evaluate("([k,s,m])=>localStorage.setItem(k,JSON.stringify({version:1,seed:s,moves:m}))",[STORE,id_,actions])
        desk.reload()
        assert desk.locator('#pot-title').inner_text()==outcome
        terminal[id_]=outcome
    desk.locator('#new').click()
    assert desk.locator('#deal-id').inner_text()!='№ 16'
    assert desk.locator('#take').is_enabled()
    desk.evaluate("(k)=>localStorage.setItem(k,JSON.stringify({version:1,seed:1921,moves:['take','take']}))",STORE)
    desk.reload()
    if not desk.locator('#ledger').evaluate("e=>e.open"): desk.locator('#ledger summary').click()
    desk.locator('#review').click()
    assert 'by 2 points' in desk.locator('#analysis-text').inner_text()
    blocked=browser.new_page()
    blocked.add_init_script("Storage.prototype.getItem = Storage.prototype.setItem = ()=>{throw new Error('storage unavailable')}")
    blocked.goto(URL)
    assert 'Saving is unavailable' in blocked.locator('#notice').inner_text()
    blocked.locator('#pass').click()
    blocked.wait_for_function("!document.querySelector('#take').disabled")
    assert not errors, errors
    print(json.dumps({'opening':'-1 point','desktop':[1280,850],'mobile':[375,812],'modalKeyboard':'Enter, Escape','resumedOpponent':True,'replay':'0 → 1 → live','result':settlement,'completeRecord':record,'mobileTouch':'pass + CPU response','storageRecovery':True,'blockedStoragePlayable':True,'320pxMobileLabels':size,'terminalRecords':terminal,'decisionReview':{'take':6,'pass':8,'missedMargin':2},'pageErrors':errors},indent=2))
    browser.close()
