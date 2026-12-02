"""Optional UI regression check. Requires Python Playwright and Chromium."""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parent.parent
with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(base))) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium',
                                 args=['--no-sandbox','--disable-dev-shm-usage'])
    page = browser.new_page(viewport={'width':1360,'height':900},
                            accept_downloads=True, reduced_motion='reduce')
    failures=[]
    page.on('pageerror', lambda error: failures.append(str(error)))
    page.goto('http://127.0.0.1:'+str(server.server_port)+'/index.html')
    page.evaluate('document.fonts.ready')
    assert '1325-05-20' in page.locator('.date').inner_text()
    page.screenshot(path=base/'evidence'/'desktop.png', full_page=True)
    page.click('[data-mode=verify]')
    assert '相符' in page.locator('.status').inner_text()
    page.fill('#label','1325-05-13')
    assert '不符' in page.locator('.status').inner_text()
    page.fill('#label','1752-09-10')
    page.select_option('#civil','britain1752')
    assert '改革' in page.locator('.error').inner_text()
    assert page.locator('#download').is_disabled()
    page.click('[data-mode=compare]')
    assert page.locator('.date').inner_text()=='35 天'
    page.fill('#year','2025')
    assert page.locator('.date').inner_text()=='同日'
    page.fill('#year','2024')
    page.screenshot(path=base/'evidence'/'comparison.png',full_page=True)
    page.locator('#sample').focus()
    page.keyboard.press('Enter')
    assert page.locator('#year').input_value()=='1325'
    with TemporaryDirectory() as tmp, page.expect_download() as download:
        page.click('#download')
        path=Path(tmp)/'record.json'
        download.value.save_as(path)
        record=json.loads(path.read_text())
        assert record['result']['date']['jdn']==2205154
    page.set_viewport_size({'width':390,'height':844})
    page.screenshot(path=base/'evidence'/'mobile.png',full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('#relation').select_option('on')
    assert page.locator('#weekday').is_disabled()
    assert '1325-05-16' in page.locator('.date').inner_text()
    assert not failures, failures
    browser.close()
print('Three real screenshots; core controls, mismatch/gap recovery, keyboard, export and narrow viewport passed.')
