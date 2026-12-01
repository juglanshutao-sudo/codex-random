"""Exercise calibration and safe import in real Chromium via Playwright."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import threading
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
BAD = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 20"
 onload="document.body.remove()"><script>document.body.remove()</script>
 <image href="https://example.invalid/network.png"/>
 <rect width="80" height="20" style="fill:red" fill="url(https://example.invalid/fill)"/>
 <foreignObject><p xmlns="http://www.w3.org/1999/xhtml">ignored</p></foreignObject>
</svg>"""


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def read_report(page):
    with page.expect_download() as job:
        page.locator('#download').click()
    return json.loads(job.value.path().read_text())


def verify(page, origin):
    errors = []
    requests = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('request', lambda request: requests.append(request.url))
    page.goto(origin)
    assert page.locator('figure').count() == 3
    modes = ['xMidYMid meet', 'xMidYMid slice', 'xMinYMin slice', 'none']
    errors_by_mode = {}
    for mode in modes:
        page.select_option('#mode', mode)
        report = read_report(page)
        assert report['schema_version'] == 1
        rows = [row for frame in report['viewports'] for row in frame['scopes']]
        assert len(rows) == 6 and rows[1]['parent'] == 0
        errors_by_mode[mode] = max(row['maxRelativeError'] for row in rows)
        assert errors_by_mode[mode] < 1e-5, (mode, errors_by_mode)
        root = rows[0]
        assert abs(root['matrix'][0] - root['matrix'][1]) > 0.1 if mode == 'none' else True
    assert page.locator('#plates').inner_text().count('拉伸') == 3
    page.locator('#file').set_input_files({
        'name': 'isolation.svg', 'mimeType': 'image/svg+xml', 'buffer': BAD.encode()})
    report = read_report(page)
    assert {'script','image','foreignObject','@onload','@style','@fill'} <= set(report['omitted'])
    assert page.locator('#plates script, #plates image, #plates foreignObject').count() == 0
    assert all(url.startswith(origin) for url in requests), requests
    page.locator('#source').fill('<svg viewBox="0 0 0 20"/>')
    assert page.locator('#download').is_disabled()
    page.locator('#audit').click()
    assert page.locator('#download').is_disabled()
    assert page.locator('#message').get_attribute('data-error') is not None
    page.locator('#reset').click()
    assert page.locator('#download').is_enabled()
    assert not errors, errors
    print('Root and nested CTM max relative errors:', errors_by_mode)
    print('Import, inert preview, report download, rejection and reset passed')


def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=BASE))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=os.getenv('CHROMIUM', '/usr/bin/chromium'), args=['--no-sandbox'])
            origin = f'http://127.0.0.1:{server.server_port}/'
            print('Chromium', browser.version)
            for name, width, height in [('desktop', 1280, 850), ('mobile', 390, 844)]:
                page = browser.new_page(viewport={'width': width, 'height': height}, accept_downloads=True)
                if name == 'desktop':
                    verify(page, origin)
                else:
                    page.goto(origin)
                    assert page.locator('figure').count() == 3
                    assert page.evaluate('document.documentElement.scrollWidth') == width
                    page.locator('#mode').select_option('xMidYMid slice')
                    assert '裁切' in page.locator('#plates').inner_text()
                page.screenshot(path=BASE/'evidence'/f'{name}.png',full_page=True)
                page.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()
