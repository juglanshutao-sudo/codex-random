"""Run against the frozen static site: python works-progress-v1.py PROJECT_DIRECTORY."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Thread
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def close_case(page, case, cp, dp, leaf=-1, donor=None):
    page.locator('#case').select_option(str(case))
    page.locator('#cp').select_option(cp)
    page.locator('#dp').select_option(dp)
    page.locator('#leaf').select_option(str(leaf))
    if donor:
        page.locator('#donor').select_option(donor)
    page.locator('#submit').click()
    assert '准予归档' in page.locator('#verdict').inner_text()

with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=Path(sys.argv[1]).resolve())) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        ctx = browser.new_context()
        a, b = ctx.new_page(), ctx.new_page()
        a.goto(url)
        b.goto(url)
        close_case(a, 0, 'A', 'C', 1, 'B')
        close_case(b, 1, 'B', 'C')
        a.reload()
        print(json.dumps({'after_two_independent_cases': a.locator('#progress').inner_text(),
                          'case_menu': a.locator('#case').inner_text()}, ensure_ascii=False))
        ctx.close()
        browser.close()
