"""Check the 375×667 reading workflow and keyboard entry on all five boards."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import os
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=root))
Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':375,'height':667}, has_touch=True)
    page.goto(f'http://127.0.0.1:{srv.server_port}/index.html')
    page.locator('#mode').select_option('local')
    page.evaluate('scrollTo(0,0)')
    page.locator('[data-cell=b8]').tap()
    page.get_by_role('button',name='南 2',exact=True).tap()
    assert 'b6' in page.locator('#lensText').inner_text()
    for selector in ['[data-cell=b8]','[data-cell=b6]','#lensText']:
        box=page.locator(selector).bounding_box()
        print(selector, round(box['y']), round(box['y']+box['height']))
        assert 0 <= box['y'] and box['y']+box['height'] <= 667
    if os.environ.get('GATHER_MOBILE_PROOF'):
        page.screenshot(path=os.environ['GATHER_MOBILE_PROOF'])
    for setup in ['classic','bridge','gift','double','defense']:
        page.locator('#setup').select_option(setup)
        cell=page.locator('#board [tabindex="0"]')
        assert '玄青棋' in cell.get_attribute('aria-label')
        cell.focus()
        page.keyboard.press('Enter')
        assert page.locator('#rays button').count()==8
    print('Five starting boards have a keyboard-selectable active piece.')
    browser.close()
srv.shutdown()
