"""Run from project root with Playwright Python, and chromium on PATH."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from shutil import which
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
http=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=root))
Thread(target=http.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{http.server_port}/index.html'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1220,'height':860}, device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url)
    page.locator('#reveal').click()
    def keyboard_cell(coord):
        # Simulate keyboard-only navigation, including from another board button.
        for _ in range(85):
            if page.evaluate("document.activeElement.dataset.cell")==coord:
                page.keyboard.press('Enter')
                return
            page.keyboard.press('Tab')
        raise AssertionError('Unreachable by Tab: '+coord)
    page.locator('#reveal').focus()
    keyboard_cell('C4')
    assert page.evaluate('Boolean(document.activeElement.dataset.cell)')
    assert page.locator('#count').inner_text().startswith('1 / 1')
    for c in ['E3','D3']:
        keyboard_cell(c)
    assert page.locator('#status').inner_text()=='黑方获胜'
    assert page.evaluate("document.activeElement.id")=='back'
    page.locator('#back').click()
    page.reload()
    assert page.locator('#count').inner_text().startswith('2 / 3')
    page.locator('#forward').click()
    assert '四连' in page.locator('#witness').inner_text()
    page.locator('summary').click()
    page.locator('#record').fill('A3 A3 | @0')
    page.locator('#importRec').click()
    assert '非法' in page.locator('#feedback').inner_text()
    page.locator('#exportRec').click()
    saved=page.locator('#record').input_value()
    page.locator('#study').select_option('free')
    page.locator('#record').fill(saved)
    page.locator('#importRec').click()
    assert page.locator('#count').inner_text().startswith('3 / 3')
    m=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True, reduced_motion='reduce')
    m.goto(url)
    m.locator('#study').select_option('cross')
    m.locator('[data-cell="C2"]').tap()
    assert m.locator('#status').inner_text()=='白方获胜'
    assert m.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert '首手达成目标' in m.locator('#verdict').inner_text()
    assert '三四同成' in m.locator('#witness').inner_text()
    m.locator('#reset').tap()
    m.locator('[data-cell="D3"]').tap()
    assert '首手未达目标' in m.locator('#verdict').inner_text()
    assert '四连取胜' in m.locator('#witness').inner_text()
    assert '优先' not in m.locator('#witness').inner_text()
    page.locator('#reset').click()
    page.locator('[data-cell="B4"]').click()
    page.locator('#explain').click()
    assert '对方可以应C4' in page.locator('#exampleLine').inner_text()
    before=page.locator('#trail').inner_text()
    page.locator('#proofOpen').click()
    assert page.locator('#proofDialog').is_visible()
    assert '白C4' in page.locator('#replyChoice option:checked').inner_text()
    assert page.locator('#replyChoice option').count()==5
    page.locator('#proofNext').click()
    assert 'C4' in page.locator('#proofAt').inner_text()
    page.screenshot(path=root/'evidence/v3-proof-desktop.png',full_page=True)
    for i in range(5):
        page.locator('#replyChoice').select_option(str(i))
        while page.locator('#proofNext').is_enabled():
            page.locator('#proofNext').click()
        assert ('方胜' in page.locator('#proofAt').inner_text() or '和棋' in page.locator('#proofAt').inner_text())
    page.keyboard.press('Escape')
    assert not page.locator('#proofDialog').is_visible()
    assert page.locator('#trail').inner_text()==before
    m.set_viewport_size({'width':320,'height':720})
    m.locator('#reset').tap()
    m.locator('[data-cell="C2"]').tap()
    m.locator('#explain').tap()
    m.locator('#proofOpen').tap()
    assert m.locator('#replyChoice').is_disabled()
    assert m.locator('#proofNext').is_disabled()
    assert m.locator('#proofPreview .win').count()==4
    assert m.locator('#proofPreview .loss').count()==3
    assert m.evaluate('document.documentElement.scrollWidth<=innerWidth')
    m.screenshot(path=root/'evidence/v3-proof-mobile.png',full_page=True)
    print('Tactical verdict distinction, keyboard focus, exhaustive B4 replies previewed, Escape restored line, 320px touch checked.')
    assert not errors,errors
    print('Keyboard win, replay+reload, reject invalid import, round trip, mobile multi-axis tap and width checked.')
