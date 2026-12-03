"""Operate the public offline UI in Chromium and save actual observations."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]) if len(sys.argv) > 1 else base / 'evidence'
out.mkdir(parents=True, exist_ok=True)
checks = []
server=ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=base))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/index.html"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'), args=['--no-sandbox'])
    desk = browser.new_page(viewport={'width': 1360, 'height': 900}, reduced_motion='reduce')
    errors=[]
    desk.on('pageerror', lambda e: errors.append(str(e)))
    desk.goto(url)
    def move(page, edge, touch=False):
        for element in [f'#lamp{edge[0]}', f'#lamp{edge[1]}', '#commit']:
            target = page.locator(element)
            target.tap() if touch else target.click()
    def new(page, mode):
        page.locator('#mode').select_option(mode)
        page.locator('#start').click()
    def snap(page, name):
        page.evaluate('window.scrollTo(0,0)')
        page.screenshot(path=out / name, animations='disabled')
    snap(desk, 'opening.png')
    desk.set_viewport_size({'width':1280,'height':720})
    assert desk.locator('#commit').bounding_box()['y']+desk.locator('#commit').bounding_box()['height']<=720
    checks.append({'laptop1280x720':'confirmation visible without scrolling'})
    desk.set_viewport_size({'width':1360,'height':900})
    desk.locator('#rules').click(); assert desk.locator('#dialog').is_visible(); desk.keyboard.press('Escape')
    desk.keyboard.press('a'); desk.keyboard.press('c'); assert 'A — C' in desk.locator('#selection').inner_text(); desk.keyboard.press('Enter')
    assert desk.locator('#occupied').inner_text()=='1'
    desk.locator('#lampA').click(); desk.locator('#lampC').click()
    assert '已接通' in desk.locator('#feedback').inner_text() and desk.locator('#commit').is_disabled()
    desk.locator('#lampA').click()
    for e in 'EF BC CE AD DF BD AE AB'.split(): move(desk,e)
    cert=desk.locator('#certificate').inner_text(); assert 'ABC' in cert and 'ABD' in cert
    assert desk.locator('#lampB').is_disabled() and desk.locator('#commit').is_disabled()
    snap(desk, 'certificate.png')
    desk.locator('#prev').click(); assert desk.locator('#certificate').is_hidden() and desk.locator('#lampB').is_disabled()
    desk.locator('#live').click(); assert desk.locator('#certificate').is_visible()
    desk.locator('#exchange').click(); code=desk.locator('#share').input_value();assert code=='TC1/AC-EF-BC-CE-AD-DF-BD-AE-AB'
    for invalid in [code+'-DE','TC1/AB-AB','TC1/<bad>']:
        desk.locator('#share').fill(invalid);desk.locator('#read').click();assert desk.locator('#error').inner_text()
    desk.locator('#share').fill(code);desk.locator('#read').click();assert '第 0 / 9' in desk.locator('#viewstate').inner_text()
    for step in range(9):desk.locator('#next').click()
    assert desk.locator('#certificate').inner_text()==cert
    checks.append({'localKeyboardAndMouse':code,'multiTriangleCertificate':cert,'illegalImportsRejected':3,'replayedPlies':9})
    new(desk,'cpu');move(desk,'AB');desk.wait_for_function("document.querySelector('#occupied').textContent==='2'");checks.append({'computerResponse':desk.locator('#moves').inner_text()})
    answers=['BD','EF','AC']; puzzles=[]
    for i,answer in enumerate(answers):
        new(desk,'p'+str(i)); first=int(desk.locator('#occupied').inner_text());desk.locator('#prev').click();assert desk.locator('#occupied').inner_text()==str(first-1);desk.locator('#live').click()
        desk.locator('#hint').click();details=desk.locator('#analysis').inner_text(); assert answer==desk.locator('.sampleline').inner_text()[:2]
        line=desk.locator('.sampleline').inner_text().split(' → ')
        if i==1:
            desk.locator('#lampE').click();desk.locator('#lampF').click();snap(desk,'desktop.png');desk.locator('#commit').click()
        else: move(desk,line[0])
        for idx in range(1,len(line)):
            if idx%2:desk.wait_for_function('(n)=>document.querySelector("#occupied").textContent===String(n)',arg=first+idx+1)
            else:move(desk,line[idx])
        assert '残局目标达成' in desk.locator('#certificate').inner_text();puzzles.append({'puzzle':i+1,'hint':details,'result':desk.locator('#certificate').inner_text()})
    checks.append({'challenges':puzzles})
    phone=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce')
    phone.on('pageerror', lambda e: errors.append(str(e)));phone.goto(url)
    phone.locator('#mode').select_option('p0');phone.locator('#start').tap();phone.locator('#lampB').tap();phone.locator('#lampD').tap()
    snap(phone,'mobile.png');assert phone.locator('#selection').inner_text()=='B — D';phone.locator('#commit').tap();phone.wait_for_function("document.querySelector('#certificate').hidden===false")
    assert phone.evaluate('document.documentElement.scrollWidth===innerWidth')
    checks.append({'touch390':phone.locator('#certificate').inner_text(),'lampWidth':phone.locator('#lampA').bounding_box()['width'],'horizontalOverflow':False,'browser':browser.version,'errors':errors});assert not errors
    browser.close()
server.shutdown()
print(json.dumps(checks,ensure_ascii=False,indent=2))
