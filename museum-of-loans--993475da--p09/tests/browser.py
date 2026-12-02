"""Exercise only the public page controls in a fresh Chromium context."""
from pathlib import Path
from json import dumps
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/index.html' 
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1330,'height':880},reduced_motion='reduce')
    errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(url);page.screenshot(path=ROOT/'evidence/desktop.png',full_page=True)
    page.get_by_role('button',name='How to play').click()
    assert page.get_by_role('dialog').is_visible()
    page.keyboard.press('Escape')
    page.locator('[data-choice="1"]').focus();page.keyboard.press('Enter')
    page.locator('[data-pos="0"]').focus();page.keyboard.press('Space')
    assert 'Early return' in page.locator('#decision').inner_text()
    page.reload();assert 'Early return' in page.locator('#decision').inner_text()
    page.locator('#commit').click()
    for i in range(1,12):
        if i in (4,8):
            page.locator('#pass').click()
        else:
            page.locator('.offer').nth(i%page.locator('.offer').count()).click()
            page.locator('[data-pos]').nth((i*5)%6).click()
        page.locator('#commit').click()
    assert page.locator('#month-name').inner_text()=='Season complete'
    total=page.locator('#total').inner_text()
    page.reload();assert page.locator('#total').inner_text()==total and page.locator('#month-name').inner_text()=='Season complete'
    page.screenshot(path=ROOT/'evidence/ending.png',full_page=True)
    page.get_by_role('button',name='Loan register',exact=True).click()
    assert page.locator('.archive-row').count()==12
    page.get_by_role('button',name='December →').click()
    assert page.get_by_text('Return record',exact=True).is_visible()
    page.get_by_role('button',name='← Earlier').click()
    assert 'November' in page.locator('#dialog-content h2').inner_text()
    page.keyboard.press('Escape')
    page.locator('#commit').click();page.locator('#replay-confirm').click()
    assert page.locator('#total').inner_text()=='0' and page.locator('#month-name').inner_text()=='January'
    page.locator('[data-open="edition"]').click();page.locator('#new-seed').fill('7');page.locator('#new-form button[type=submit]').click()
    assert page.locator('#edition-num').inner_text()=='0007'
    phone=browser.new_page(viewport={'width':380,'height':790},is_mobile=True,has_touch=True,device_scale_factor=1)
    phone.goto(url)
    assert phone.evaluate('document.documentElement.scrollWidth===innerWidth')
    phone.screenshot(path=ROOT/'evidence/mobile.png',full_page=True)
    phone.locator('[data-choice="2"]').tap();phone.locator('[data-pos="2"]').tap()
    phone.locator('#commit').tap()
    assert phone.locator('#month-name').inner_text()=='February'
    assert not errors,errors
    print(dumps({'desktop':[1330,880],'mobile':[380,790],'finished_score':int(total),'campaign_months':12,'register_rows':12,'errors':errors,'draft_and_ending_reloaded':True,'keyboard_and_touch':True,'replay_and_new_seed':True},indent=2))
    # A fixed term-aware sequence, performed through the public controls, produces a gallery view.
    import json
    run=next(r for r in json.loads((ROOT/'evidence/strategies.json').read_text()) if r['seed']==1847 and r['policy']=='term-aware')
    demo=browser.new_page(viewport={'width':1330,'height':880});demo.goto(url)
    for pick,slot in run['moves'][:5]:
        if pick is None: demo.locator('#pass').click()
        else:
            demo.locator('[data-choice]').nth(pick).click();demo.locator('[data-pos]').nth(slot).click()
        demo.locator('#commit').click()
    pick,slot=run['moves'][5]
    if pick is None: demo.locator('#pass').click()
    else:
        demo.locator('[data-choice]').nth(pick).click();demo.locator('[data-pos]').nth(slot).click()
    demo.screenshot(path=ROOT/'evidence/in-play.png',full_page=True)
    browser.close()

server.shutdown()
