"""Exercise calibration and safe import in real Chromium via Playwright."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from io import BytesIO
import json
import os
import threading
from PIL import Image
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
        assert report['schema_version'] == 2
        rows = [row for frame in report['viewports'] for row in frame['scopes']]
        assert len(rows) == 6 and rows[1]['parent'] == 0
        errors_by_mode[mode] = max(row['maxRelativeError'] for row in rows)
        assert errors_by_mode[mode] < 1e-5, (mode, errors_by_mode)
        root = rows[0]
        assert abs(root['matrix'][0] - root['matrix'][1]) > 0.1 if mode == 'none' else True
    assert page.locator('#plates').inner_text().count('拉伸') == 3
    page.locator('#source').fill(
        '<svg viewBox="0 0 100 100"><svg x="10px " width="20px " '
        'height="20px " viewBox="0 0 20 20"><rect width="20" height="20"/></svg></svg>')
    page.locator('#audit').click()
    nested = read_report(page)['viewports'][0]['scopes'][1]
    assert nested['viewport'] == [10, 0, 20, 20]
    assert nested['maxRelativeError'] < 1e-5
    page.fill('#sizes', '100×100')
    page.fill('#source', '<svg viewBox="0 0 100 100"><rect width="100" height="100" fill="#008000"/>'
        '<svg x="80" y="10" width="40" height="20" viewBox="0 0 40 20">'
        '<rect width="40" height="20" fill="#ff0000"/>'
        '<svg x="25" width="10" height="10" viewBox="0 0 10 10">'
        '<rect width="10" height="10" fill="#0000ff"/></svg></svg></svg>')
    page.locator('#audit').click()
    scopes = read_report(page)['viewports'][0]['scopes']
    assert scopes[1]['rootViewport'] == [80, 10, 40, 20]
    assert scopes[1]['effectiveViewport'] == [80, 10, 20, 20]
    assert scopes[1]['visibleSource'] == [0, 0, 20, 20]
    assert scopes[2]['ancestorClipped'] and scopes[2]['visibleSource'] is None
    assert page.locator('.scope-marker').all_text_contents() == ['1']
    preview = Image.open(BytesIO(page.locator('.preview').screenshot())).convert('RGB')
    assert preview.getpixel((int(preview.width*.94),int(preview.height*.24))) == (255,0,0)
    assert preview.getpixel((int(preview.width*.75),int(preview.height*.24))) == (0,128,0)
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
    print('Trailing px whitespace, ancestor clipping with two pixel probes, and hidden descendants passed')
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
                    assert page.locator('#results-shortcut').is_visible()
                    page.locator('#results-shortcut').click()
                    assert page.evaluate('location.hash') == '#results-title'
                    cells = page.locator('#table tbody tr').first.locator('td')
                    for index in (3, 4, 5):
                        cell = cells.nth(index).bounding_box()
                        assert cell['x'] >= 0 and cell['x'] + cell['width'] <= width
                page.screenshot(path=BASE/'evidence'/f'{name}.png',full_page=True)
                page.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()
