"""Exercise the portable shelf and relative paths; requires Chromium and Playwright."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--screens', type=Path, help='directory for desktop and phone PNGs')
parser.add_argument('--chromium', default='/usr/bin/chromium')
options = parser.parse_args()
batch = Path(__file__).resolve().parent
root = batch.parents[2]
if options.screens:
    options.screens.mkdir(parents=True, exist_ok=True)

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(root))) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}/'
    url = base + (batch/'index.html').relative_to(root).as_posix()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=options.chromium,
                                     args=['--no-sandbox', '--disable-dev-shm-usage'])
        for device, width, height in [('desktop', 1280, 900), ('phone', 390, 844)]:
            page = browser.new_page(viewport={'width':width, 'height':height},
                                    reduced_motion='reduce')
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            assert page.goto(url).ok
            page.evaluate('document.fonts.ready')
            assert page.locator('article').count() == 16
            assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
            urls = page.locator('[href],img[src],audio[src]').evaluate_all(
                'elements => elements.map(el => el.href || el.src)')
            for target in set(urls):
                assert target.startswith(base), target
                name = unquote(urlsplit(target).path)
                assert (root/name.lstrip('/')).resolve().is_relative_to(root)
                response = page.request.head(target)
                assert response.ok, (target, response.status)
            image = page.locator('article img').first
            image.scroll_into_view_if_needed()
            image.evaluate('image => image.decode()')
            page.evaluate('scrollTo(0,0)')
            if options.screens:
                page.screenshot(path=options.screens/f'{device}.png')
            filters = page.locator('.filters button')
            for i in range(1, filters.count()):
                button = filters.nth(i)
                button.click()
                chosen = button.get_attribute('data-cat')
                visible = page.locator('article:visible')
                assert visible.count() >= 1
                assert all(v == chosen for v in visible.evaluate_all('els => els.map(e=>e.dataset.cat)'))
                assert page.locator('#total').inner_text() == f'{visible.count()} 项'
            filters.first.click()
            assert page.locator('article:visible').count() == 16
            page.locator('article summary').first.click()
            assert page.locator('article details[open] code').first.is_visible()
            assert not errors, errors
            print(device, width, 'px;', len(set(urls)), 'linked resources;', filters.count()-1,
                  'category filters; 16 works; run instructions opened')
            page.close()
        browser.close()
    server.shutdown()
