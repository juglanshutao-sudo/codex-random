"""Capture real Chromium desktop and mobile views using installed Playwright."""
from pathlib import Path
from functools import partial
from threading import Thread
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=root))
Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/index.html'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    errors = []
    for label, viewport, mobile in [('desktop', {'width': 1320, 'height': 820}, False), ('mobile', {'width': 390, 'height': 844}, True)]:
        page = browser.new_page(viewport=viewport, is_mobile=mobile, has_touch=mobile, reduced_motion='reduce')
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url)
        page.get_by_role('heading', name='First light').wait_for()
        page.screenshot(path=str(root / 'evidence' / (label+'.png')))
        if not mobile:
            for stage in range(2):
                seq=page.evaluate('(i)=>Dock.solve(Dock.parse(Yards[i].rows)).route',stage)
                for d in seq:page.keyboard.press({'R':'ArrowRight','L':'ArrowLeft','U':'ArrowUp','D':'ArrowDown'}[d])
                page.locator('#next').click()
            page.screenshot(path=str(root/'evidence'/'desktop-freight.png'))
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.close()
    assert not errors, errors
    print('Chromium',browser.version,'desktop 1320x820; mobile 390x844 touch. No overflow or page error.')
    browser.close()
