"""Optional UI regression check. Requires Python Playwright and Chromium."""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect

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
    assert page.locator('#year').input_value()=='1325', 'Switching mode changed the charter year'
    assert '1583' in page.locator('.error').inner_text()
    page.click('[data-mode=resolve]')
    assert '1325-05-20' in page.locator('.date').inner_text()
    page.fill('#year','1818')
    page.select_option('#rule','gregorian')
    page.select_option('#feast','pentecost')
    page.select_option('#relation','before')
    page.select_option('#weekday','sun')
    assert '1818-05-03' in page.locator('.date').inner_text()
    assert '2385193' in page.locator('#report').inner_text()
    page.click('[data-mode=compare]')
    assert page.locator('#year').input_value()=='1818'
    assert page.locator('th').last.inner_text()=='统一格里历日期'
    page.click('[data-mode=verify]')
    assert page.locator('#year').input_value()=='1818'
    page.select_option('#civil','gregorian')
    page.fill('#label','1818-05-03')
    assert '相符' in page.locator('.status').inner_text()
    page.fill('#label','1818-05-02')
    assert '-1 天' in page.locator('.status').inner_text()
    page.screenshot(path=base/'evidence'/'verify.png',full_page=True)
    page.click('[data-mode=compare]')
    page.fill('#year','2024')
    assert page.locator('.date').inner_text()=='35 天'
    page.fill('#year','2025')
    assert page.locator('.date').inner_text()=='同日'
    page.fill('#year','2024')
    page.screenshot(path=base/'evidence'/'comparison.png',full_page=True)
    page.locator('#sample').focus()
    page.keyboard.press('Enter')
    assert page.locator('#year').input_value()=='1325'
    with TemporaryDirectory() as tmp:
        with page.expect_download() as download:
            page.click('#download')
        path=Path(tmp)/'record.json'
        download.value.save_as(path)
        record=json.loads(path.read_text())
        assert record['result']['date']['jdn']==2205154
        page.fill('#year','1667')
        page.set_input_files('#record-file',path)
        expect(page.locator('#audit-result')).to_contain_text('复核一致')
        assert page.locator('#year').input_value()=='1325'
        record['result']['date']['julian']='1325-05-19'
        path.write_text(json.dumps(record))
        page.set_input_files('#record-file',path)
        expect(page.locator('#audit-result')).to_contain_text('1325-05-19 → 1325-05-20')
        assert '1325-05-20' in page.locator('.date').inner_text()
        page.screenshot(path=base/'evidence'/'audit.png',full_page=True)
        path.write_text('{"schema":"paschal-desk/8"}')
        page.set_input_files('#record-file',path)
        expect(page.locator('#audit-result')).to_contain_text('不支持的核年记录版本')
        assert page.locator('#year').input_value()=='1325'
        page.click('#sample')
    page.set_viewport_size({'width':390,'height':844})
    page.screenshot(path=base/'evidence'/'mobile.png',full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('#relation').select_option('on')
    assert page.locator('#weekday').is_disabled()
    assert '1325-05-16' in page.locator('.date').inner_text()
    page.locator('header a').focus()
    page.keyboard.press('Enter')
    assert page.locator('#references').evaluate('el => el.open')
    assert page.locator('#references a').first.is_visible()
    assert not failures, failures
    browser.close()
print('Five screenshots; archival lookup, mode continuity, negative/positive verification, recovery, methods, export and record replay passed.')
