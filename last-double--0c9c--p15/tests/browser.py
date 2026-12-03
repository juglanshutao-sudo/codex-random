"""Drive the shipped page with Chromium. Pass --shots v1 or v3 to capture."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(); p.add_argument('--shots'); args=p.parse_args()
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from functools import partial
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/index.html'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    desk=browser.new_page(viewport={'width':1280,'height':850})
    errors=[]; desk.on('pageerror',lambda e:errors.append(str(e)))
    desk.goto(url)
    def check(page): assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
    check(desk)
    if args.shots: desk.screenshot(path=ROOT/'evidence'/f'{args.shots}-desktop.png')
    desk.locator('#compare').click()
    assert desk.locator('.projection').all_inner_texts()==['Final 6 – 2','Final 4 – 4']
    for i in range(2):desk.locator('#study-next').click()
    assert 'Scored 2.' in desk.locator('.step-caption').first.inner_text()
    if args.shots: desk.screenshot(path=ROOT/'evidence'/f'{args.shots}-compare.png')
    desk.get_by_label('Line B first edge').select_option('17')
    assert desk.locator('.projection').last.inner_text()=='Final 2 – 6'
    for i in range(5): desk.locator('#study-next').click()
    assert desk.locator('#study-next').is_disabled()
    desk.locator('#close').click()
    assert desk.locator('#step').inner_text()=='0 / 0'
    print('PASS detached line comparison: 6-2, 4-4 and 2-6; complete playback without changing game')
    desk.get_by_role('button',name='Draw E1–E2',exact=True).click()
    desk.wait_for_function("document.querySelector('#turn').textContent==='Moss to move'")
    assert desk.locator('#s1').inner_text()=='02'
    while desk.locator('#board button:not(:disabled)').count():
        desk.locator('#board button:not(:disabled)').first.click()
    assert desk.locator('#turn').inner_text()=='Moss wins'
    assert desk.locator('#s0').inner_text()=='06'
    desk.reload();assert desk.locator('#turn').inner_text()=='Moss wins'
    desk.locator('#undo').click();assert desk.locator('#counter').inner_text()=='1 open edge'
    desk.locator('#prev').click();assert desk.locator('#branch').is_visible();desk.locator('#branch').click()
    desk.locator('#new').click();desk.locator('#setting').select_option('small');desk.locator('#players').select_option('local');desk.locator('#start').click()
    desk.locator('#board button').first.focus();desk.keyboard.press('Space')
    assert desk.locator('#counter').inner_text()=='11 open edges'
    desk.locator('#undo').click();assert desk.locator('#counter').inner_text()=='12 open edges'
    desk.locator('#rules').click();desk.keyboard.press('Escape');assert not desk.locator('dialog').is_visible()
    # Preserve both completed branches through switching and browser reload.
    desk.locator('#new').click();desk.locator('#setting').select_option('handout');desk.locator('#start').click()
    for id in [15,16,17,18,19,20,21]: desk.locator(f'[data-id="{id}"]').click()
    assert desk.locator('#turn').inner_text()=='Drawn match'
    for i in range(7): desk.locator('#prev').click()
    desk.locator('#branch').click()
    for id in [16,15,17,18,19,20,21]: desk.locator(f'[data-id="{id}"]').click()
    assert desk.locator('#turn').inner_text()=='Moss wins'
    desk.locator('#saved button').first.click()
    assert desk.locator('#turn').inner_text()=='Drawn match'
    desk.reload();desk.locator('#saved button').first.click()
    assert desk.locator('#turn').inner_text()=='Moss wins'
    print('PASS both exact endings switch 4-4 / 6-2 after a fork and reload')
    mobile=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
    mobile.goto(url);check(mobile)
    mobile.locator('#hint').tap()
    if args.shots:mobile.screenshot(path=ROOT/'evidence'/f'{args.shots}-mobile.png')
    mobile.locator('#compare').tap()
    mobile.locator('#study-next').tap(); mobile.locator('#study-next').tap()
    check(mobile)
    assert mobile.locator('dialog').evaluate('el=>el.scrollWidth===el.clientWidth')
    mobile.locator('#close').tap()
    mobile.locator('[data-id="16"]').tap()
    mobile.wait_for_function("document.querySelector('#s1').textContent==='02'")
    assert not errors,errors
    print('PASS desktop 1280x850: exact handout 6-2, settled reload, undo, replay, branch, local keyboard move, rules Escape')
    print('PASS touch 390x844: analysis, tapped handout, CPU double closure; no horizontal overflow')
    browser.close()
