"""Run the three levels in Chromium and capture actual desktop and touch states."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import os
import sys
from playwright.sync_api import sync_playwright
from urllib.parse import urlsplit

root=Path(__file__).resolve().parents[1]
class QuietServer(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
if len(sys.argv)>1:
    url=sys.argv[1]
else:
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietServer,directory=root))
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/index.html'
out=Path(os.getenv('TIDE_EVIDENCE',str(root/'evidence')))
out.mkdir(parents=True,exist_ok=True)
def release(p):
    p.locator('#release').click()
    p.wait_for_function("!document.querySelector('#release:disabled')")
def close(p): p.locator('#close').click()
def check_width(p):
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    print("Chromium",browser.version)
    ctx=browser.new_context(viewport={'width':1280,'height':880},device_scale_factor=1)
    p=ctx.new_page()
    errors=[]
    p.on('pageerror',lambda err: errors.append(str(err)))
    p.goto(url);p.locator('.piece').last.wait_for();p.evaluate('document.fonts.ready')
    check_width(p);p.screenshot(path=out/'desktop.png')
    p.locator('#guide').click();assert p.get_by_text('怎样换壳？').is_visible()
    p.keyboard.press('Escape')
    p.locator('[data-action="A1"]').focus();p.keyboard.press('Enter')
    assert p.locator('#undo').is_visible()
    p.reload(); assert p.locator('#undo').is_visible()
    p.locator('#undo').click();assert not p.locator('#undo').count()
    release(p);assert p.locator('#log details').count()==1
    p.reload();assert p.locator('#log details').count()==1
    release(p);release(p)
    assert p.get_by_text('全员安居').is_visible()
    assert p.locator('.score-big').inner_text()=='60'
    print('Desktop keyboard, undo, pending and committed reload, habitat 1 perfect')
    close(p);p.locator('#level').select_option('1')
    release(p);release(p);release(p)
    assert int(p.locator('.score-big').inner_text())<60
    close(p);p.locator('#restart').click();p.locator('#confirmrestart').click()
    p.emulate_media(reduced_motion='reduce')
    p.locator('[data-action="B1"]').click();release(p)
    p.locator('[data-action="A2"]').click();release(p);release(p)
    assert p.locator('.score-big').inner_text()=='60'
    p.locator('#next').click()
    p.locator('[data-action="A>"]').click();assert p.locator('.pool').nth(1).locator('.piece').count()==4
    release(p);release(p);p.locator('[data-action="B3"]').click();release(p)
    assert p.locator('.score-big').inner_text()=='60'
    p.screenshot(path=out/'result.png')
    shared=p.locator('#share').input_value()
    assert urlsplit(shared).fragment=='T1-3-ax.0.b3'
    other=browser.new_context(reduced_motion='reduce',viewport={'width':1280,'height':880})
    fresh=other.new_page();fresh.goto(shared);assert fresh.locator('.score-big').inner_text()=='60'
    fresh.locator('#playagain').click();fresh.locator('#playagain').wait_for()
    assert fresh.locator('#log details').count()==3
    fresh.goto(url+'#T1-3-b9.0.0');assert '读取失败' in fresh.locator('#plantext').inner_text()
    print('Habitat 2 poor and perfect outcomes, habitat 3 transfer and perfect, share, replay and invalid input')
    m=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce')
    phone=m.new_page();phone.goto(url);phone.evaluate('document.fonts.ready')
    check_width(phone);phone.screenshot(path=out/'mobile.png',full_page=True)
    swap=phone.locator('[data-action="A1"]').bounding_box()
    phone.touchscreen.tap(swap['x']+swap['width']/2,swap['y']-5)
    assert phone.locator('#undo').is_visible()
    phone.locator('#undo').tap()
    assert phone.locator('[data-action="A>"]').bounding_box()['height']>=44
    phone.locator('#level').select_option('2')
    phone.locator('[data-action="A>"]').tap();phone.locator('#release').tap()
    phone.locator('#release').tap();phone.locator('[data-action="B3"]').tap();phone.locator('#release').tap()
    assert phone.locator('.score-big').inner_text()=='60'
    close(phone);check_width(phone)
    phone.set_viewport_size({'width':320,'height':640});check_width(phone)
    poor=url+'#T1-3-bx.0.0'
    fresh.goto(poor)
    fresh.locator('#study').click()
    assert fresh.locator('[aria-pressed="true"]').inner_text()=='第 1 潮'
    assert fresh.locator('#variant').input_value()=='A>'
    assert fresh.locator('.outcomes tbody tr').all_inner_texts()==['原走法\t54\t56','试算\t49\t60']
    fresh.locator('#continuation summary').click()
    assert len(fresh.locator('#continuation li').all_inner_texts())==2
    fresh.screenshot(path=out/'debrief.png')
    fresh.locator('[data-turn="1"]').click()
    assert '第 2 潮'==fresh.locator('[aria-pressed="true"]').inner_text()
    fresh.locator('[data-turn="0"]').click()
    fresh.locator('#variant').select_option('.')
    assert fresh.locator('.outcomes tbody tr').last.inner_text()=='试算\t52\t59'
    fresh.locator('#variant').select_option('A>')
    fresh.locator('#practice').click()
    assert fresh.locator('#undo').is_visible() and fresh.locator('#level').input_value()=='2'
    fresh.reload()
    for a in (None,None,'B3'):
        if a: fresh.locator(f'[data-action="{a}"]').click()
        release(fresh)
    assert fresh.locator('.score-big').inner_text()=='60'
    fresh.go_back()
    assert fresh.locator('#share').input_value().endswith('T1-3-bx.0.0')
    assert int(fresh.locator('.score-big').inner_text())<60
    phone.goto(poor);phone.locator('#study').tap()
    phone.locator('#variant').select_option('A>')
    phone.locator('#continuation summary').tap()
    check_width(phone)
    assert phone.locator('#modal').evaluate('e=>e.scrollWidth<=e.clientWidth')
    phone.set_viewport_size({'width':390,'height':844})
    phone.wait_for_timeout(400)
    phone.screenshot(path=out/'debrief-mobile.png')
    print('Counterfactual: first tide 54 vs 49, ceilings 56 vs 60. Branch practice, reload, 60-point finish, original link on Back, mobile debrief: PASS')
    assert not errors,errors
    print('Touch finished habitat 3, 390 px and 320 px layouts, no desktop runtime errors.')
    browser.close()
