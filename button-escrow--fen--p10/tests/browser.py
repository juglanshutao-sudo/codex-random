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
    assert not errors, errors
    print(json.dumps({'opening':'-1 point','desktop':[1280,850],'mobile':[375,812],'modalKeyboard':'Enter, Escape','resumedOpponent':True,'replay':'0 → 1 → live','result':settlement,'completeRecord':record,'mobileTouch':'pass + CPU response','storageRecovery':True,'pageErrors':errors},indent=2))
    browser.close()
