"""Run from project root with Playwright Python, and chromium on PATH."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from shutil import which
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
http=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=root))
Thread(target=http.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{http.server_port}/index.html'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1220,'height':860}, device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url)
    page.locator('#reveal').click()
    page.screenshot(path=root/'evidence/desktop.png',full_page=True)
    page.locator('[data-cell="C4"]').focus()
    page.keyboard.press('Enter')
    assert page.locator('#count').inner_text().startswith('1 / 1')
    for c in ['E3','D3']:
        page.locator('[data-cell="'+c+'"]').click()
    assert page.locator('#status').inner_text()=='黑方获胜'
    page.locator('#back').click()
    page.reload()
    assert page.locator('#count').inner_text().startswith('2 / 3')
    page.locator('#forward').click()
    assert '四连' in page.locator('#witness').inner_text()
    page.locator('summary').click()
    page.locator('#record').fill('A3 A3 | @0')
    page.locator('#importRec').click()
    assert '非法' in page.locator('#feedback').inner_text()
    page.locator('#exportRec').click()
    saved=page.locator('#record').input_value()
    page.locator('#study').select_option('free')
    page.locator('#record').fill(saved)
    page.locator('#importRec').click()
    assert page.locator('#count').inner_text().startswith('3 / 3')
    m=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True, reduced_motion='reduce')
    m.goto(url)
    m.locator('#study').select_option('cross')
    m.locator('[data-cell="C2"]').tap()
    assert m.locator('#status').inner_text()=='白方获胜'
    assert m.evaluate('document.documentElement.scrollWidth<=innerWidth')
    m.screenshot(path=root/'evidence/mobile.png',full_page=True)
    assert not errors,errors
    print('Keyboard win, replay+reload, reject invalid import, round trip, mobile multi-axis tap and width checked.')
