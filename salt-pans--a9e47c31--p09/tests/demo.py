"""Record an actual ALBA playthrough as a silent WebM at two seconds per shift."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
from threading import Thread
from functools import partial
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from browser import ROOT, Quiet, click_shift

actions = ['harvest', 'pump1', 'pump1', 'ship0', 'harvest', 'pump0',
           'ship1', 'pump1', 'harvest', 'harvest', 'harvest', 'ship2']
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=ROOT))
Thread(target=server.serve_forever, daemon=True).start()
with TemporaryDirectory() as folder, sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1180, 'height': 960}, reduced_motion='reduce')
    page.goto(f'http://127.0.0.1:{server.server_port}')
    page.locator('.pin').first.wait_for()
    for i, action in enumerate(actions):
        page.screenshot(path=Path(folder)/f'{i:02}.png')
        click_shift(page, action)
        page.evaluate('window.scrollTo(0,0)')
    assert page.get_by_text('A full ledger', exact=True).is_visible()
    page.screenshot(path=Path(folder)/'12.png')
    browser.close()
    run(['ffmpeg','-loglevel','error','-y','-framerate','1/2',
         '-i',str(Path(folder)/'%02d.png'),'-c:v','libvpx-vp9','-pix_fmt','yuv420p',
         '-vf','fps=12','-threads','2','-b:v','0','-crf','36',
         str(ROOT/'evidence'/'season-demo.webm')],check=True)
server.shutdown()
server.server_close()
