"""Exercise the offline interface and capture the post-operation state."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
options = argparse.ArgumentParser()
options.add_argument('output', type=Path)
out = options.parse_args().output
out.mkdir(exist_ok=True, parents=True)
server = ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which('chromium'), args=['--no-sandbox'])
    for name, width, height in [('desktop', 1280, 900), ('mobile', 390, 844)]:
        page = browser.new_page(viewport={'width':width,'height':height},reduced_motion='reduce')
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto('http://127.0.0.1:%d/index.html' % server.server_port)
        assert page.locator('#rel').inner_text() == '2'
        assert page.locator('#abs').inner_text() == '10'
        page.locator('#target').fill('.9')
        page.locator('#limit').fill('24')
        page.locator('button').press('Enter')
        assert page.locator('#rel').inner_text() == '4'
        assert page.locator('#abs').inner_text() == '23'
        assert page.evaluate('document.documentElement.scrollWidth') <= width
        page.screenshot(path=str(out/(name+'.png')))
        page.locator('#preset').select_option('checker')
        assert 'Negative estimates' in page.locator('#state').inner_text()
        page.locator('#scores').fill('2,\n2,3')
        page.locator('button').click()
        assert 'Missing' in page.locator('#state').inner_text()
        assert page.locator('#results').is_hidden()
        page.locator('#preset').select_option('additive')
        assert page.locator('#results').is_visible()
        assert not errors, errors
        print(name, width, height, 'target=.9 => 4 and 23; negative, missing, recovery pass')
        page.close()
    browser.close()
server.shutdown()
server.server_close()
