"""Check natural ends, rapid source replacement and motion modes."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


root = Path(__file__).resolve().parent
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=root))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium',
        args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
    for motion in ('no-preference', 'reduce'):
        page = browser.new_page(viewport={'width': 390, 'height': 844}, reduced_motion=motion)
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        play = page.locator('#play')
        status = page.locator('#status')
        page.get_by_text('Difference', exact=True).click()
        play.click()
        page.wait_for_function("document.querySelector('#play').textContent==='Stop'", timeout=3000)
        page.get_by_text('Original', exact=True).click()
        page.get_by_text('Edited', exact=True).click()
        page.get_by_text('Difference', exact=True).click()
        page.wait_for_function("document.querySelector('#status').textContent==='Playing difference.'", timeout=3000)
        page.wait_for_function("Number.parseFloat(document.querySelector('#position').textContent)>0.25", timeout=2500)
        left = page.locator('#playhead').evaluate("element=>Number.parseFloat(element.style.left)")
        assert 0 < left < 100
        assert page.locator('#playhead').is_visible() is (motion == 'no-preference')
        assert page.locator('.edits').bounding_box()['y'] < page.locator('#spectrum').bounding_box()['y']
        if motion == 'no-preference':
            page.screenshot(path=root / 'evidence' / 'playing-mobile.png', full_page=True)
        page.wait_for_function("document.querySelector('#play').textContent==='Play'", timeout=6000)
        assert status.inner_text() == 'Finished playing difference.', status.inner_text()
        assert page.locator('#position').inner_text() == '4.00 s elapsed'
        assert page.locator('#playhead').is_hidden()
        play.click()
        page.wait_for_function("document.querySelector('#play').textContent==='Stop'", timeout=3000)
        play.click()
        assert status.inner_text() == 'Playback stopped.'
        assert page.locator('#position').inner_text() == '0.00 s elapsed'
        print(motion, 'rapid source changes and natural end passed', flush=True)
        page.close()
