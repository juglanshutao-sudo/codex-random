"""Optional visual/print check: playwright, Chromium, and pdftotext."""
import subprocess
import threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
(root/'.work').mkdir(exist_ok=True)
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root/'demo')))
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox','--disable-dev-shm-usage'])
    for name,w,h in [('desktop',1120,820),('mobile',390,844)]:
        page=browser.new_page(viewport={'width':w,'height':h}, device_scale_factor=1,reduced_motion='reduce')
        page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        page.evaluate('document.fonts.ready')
        assert page.locator('section').count() == 5
        assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
        page.screenshot(path=root/f'evidence/{name}.png')
        page.get_by_role('link',name='第5组').click()
        page.wait_for_selector('a[href="#h5"][aria-current="location"]',state='attached')
        assert page.locator('#h5').is_visible()
        with page.expect_download() as dl:
            page.get_by_text('下载分配追踪 CSV').click()
        assert dl.value.suggested_filename == 'trace.csv'
        page.evaluate('window.print = () => window.printFired = true')
        page.get_by_text('打印出发单').click()
        assert page.evaluate('window.printFired')
        if name=='desktop':
            page.pdf(path=root/'.work/sheets.pdf',prefer_css_page_size=True)
        page.close()
    print('Chromium',browser.version)
    browser.close()
server.shutdown()
server.server_close()
pages=subprocess.check_output(['pdftotext','-layout',str(root/'.work/sheets.pdf'),'-'],text=True).split('\f')
assert len(pages)==6 and all('澜湾俱乐部' in page and 'R01' in page for page in pages[:5])
print('1120×820 + 390×844: no horizontal overflow, heat navigation and download OK. Print: five identified A4 pages.')
