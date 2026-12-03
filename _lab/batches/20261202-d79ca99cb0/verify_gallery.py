"""Exercise the local catalogue, narrow-screen search and a linked research app."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from shutil import which

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
OUT = HERE / 'gallery-evidence'


def exercise(browser, url, width, height, name):
    page = browser.new_page(viewport={'width': width, 'height': height})
    try:
        page.goto(url)
        page.evaluate('document.fonts.ready')
        rows = page.locator('article:visible')
        assert rows.count() == 16
        assert rows.get_by_role('link', name='体验与演示').count() == 16
        assert rows.get_by_role('link', name='独立审查').count() == 16
        assert rows.get_by_role('link', name='运行说明').count() == 16
        page.screenshot(path=OUT / f'{name}-catalogue.png')
        page.get_by_label('类别', exact=True).select_option('F')
        assert rows.count() == 4
        page.get_by_label('查找项目').fill('潮峰')
        assert rows.count() == 1 and 'P03' in rows.first.inner_text()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=OUT / f'{name}.png')
        page.get_by_role('link', name='体验与演示').click()
        assert page.get_by_role('heading', name='潮峰之间', exact=True).count() == 1
        page.go_back()
        page.get_by_label('查找项目').fill('no_match_xyz')
        assert page.locator('#empty').is_visible()
        page.get_by_label('查找项目').fill('')
        page.get_by_label('类别', exact=True).select_option('')
        assert page.locator('#count').inner_text() == '16 项'
        print(f'{name}: 16 total, 4 studies, 1 matching crest, research link opened, empty state, reset, no horizontal overflow')
    finally:
        page.close()


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    handler = partial(SimpleHTTPRequestHandler, directory=HERE.parents[2])
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as playwright:
        Thread(target=server.serve_forever, daemon=True).start()
        path = (HERE / 'index.html').relative_to(HERE.parents[2]).as_posix()
        url = f'http://127.0.0.1:{server.server_port}/{path}'
        browser = playwright.chromium.launch(executable_path=which('chromium'), args=['--no-sandbox', '--disable-dev-shm-usage'])
        try:
            exercise(browser, url, 1440, 900, 'desktop')
            exercise(browser, url, 390, 844, 'mobile')
        finally:
            browser.close()
            server.shutdown()
