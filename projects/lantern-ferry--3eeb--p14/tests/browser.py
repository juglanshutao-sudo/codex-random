"""Real browser smoke test and reproducible desktop/mobile screenshots."""
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
shots = root / 'evidence'
handler = partial(SimpleHTTPRequestHandler, directory=str(root))
server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/index.html'
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'), args=['--no-sandbox','--disable-dev-shm-usage'])
    page = browser.new_page(viewport={'width':1320,'height':940}, accept_downloads=True)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url); page.evaluate('document.fonts.ready')
    assert page.locator('#title').inner_text() == '芦汀初渡'
    pick = lambda n: page.locator(f'button[data-person="{n}"]').click()
    pick(0);pick(2)
    assert '载重 2 / 3' in page.locator('#forecast').inner_text()
    page.screenshot(path=shots/'desktop.png')
    page.locator('#sail').click()
    page.reload()
    assert page.locator('#clock').inner_text() == '已过 1 / 6 响'
    pick(2);page.locator('#sail').click();pick(1);pick(2);page.locator('#sail').click()
    assert '全员抵岸' in page.locator('#forecast').inner_text()
    with page.expect_download() as event:page.locator('#exportBtn').click()
    replay=json.loads(Path(event.value.path()).read_text())
    assert replay['moves']==[5,4,6]
    page.locator('#log button').first.click()
    assert '第 1 / 3 响' in page.locator('#frame').inner_text()
    page.locator('#prev').click();assert page.locator('#clock').inner_text()=='已过 0 / 6 响'
    page.locator('#resume').click();page.locator('#goNext').click()
    assert page.locator('#title').inner_text()=='雾港换灯'
    page.locator('#file').set_input_files({'name':'trip.json','mimeType':'application/json','buffer':json.dumps(replay).encode()})
    page.locator('dialog .confirm').click()
    assert '全员抵岸' in page.locator('#forecast').inner_text()
    page.locator('#undo').click()
    with page.expect_file_chooser() as chooser:page.locator('#importBtn').click()
    chooser.value.set_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
    page.wait_for_function("document.querySelector('#saveNote').innerText.includes('失败')")
    assert page.locator('#clock').inner_text()=='已过 2 / 6 响'
    page.locator('#routesBtn').click();page.locator('.routeBtn').nth(2).click()
    page.locator('#hint').click();page.locator('#hint').click();page.locator('#hint').click()
    assert '候潮' in page.locator('#hintText').inner_text()
    page.locator('#wait').click()
    assert page.locator('#clock').inner_text()=='已过 1 / 10 响'
    page.locator('#rulesBtn').click();page.keyboard.press('Escape')
    page.locator('#routesBtn').click()
    assert page.locator('.atlasRow button').count()==36
    page.get_by_role('button', name='残灯第01签', exact=True).click()
    for load in [10,2,5,0,8,26,4,0,36]:
        if load:
            for i in range(6):
                if load & (1 << i):pick(i)
            page.locator('#sail').click()
        else:page.locator('#wait').click()
    assert '用时 9 响' in page.locator('#forecast').inner_text()
    page.reload()
    assert '全员抵岸' in page.locator('#forecast').inner_text()
    page.locator('#log button').nth(5).click()
    page.screenshot(path=shots/'atlas'/'replay.png', full_page=True)
    page.locator('#resume').click()
    with page.expect_download() as event:page.locator('#exportBtn').click()
    hard_replay=json.loads(Path(event.value.path()).read_text())
    assert hard_replay=={'format':'dengdu-replay','version':1,'route':'tide-3-1','moves':[10,2,5,0,8,26,4,0,36]}
    page.locator('#goNext').click()
    assert page.locator('#title').inner_text()=='残灯第02签'
    page.locator('#routesBtn').click()
    assert '纪录 9 响' in page.locator('.atlasRow button.cleared').get_attribute('aria-label')
    page.keyboard.press('Escape')
    phone=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    phone.goto(url);phone.evaluate('document.fonts.ready')
    phone.locator('[data-person="0"]').tap()
    assert '载重 1 / 3' in phone.locator('#forecast').inner_text()
    assert '需要 2 光' in phone.locator('#forecast').inner_text()
    assert phone.locator('canvas').evaluate("el => getComputedStyle(el).objectFit") == 'cover'
    assert phone.evaluate('document.documentElement.scrollWidth <= innerWidth')
    phone.screenshot(path=shots/'mobile.png', full_page=True)
    browser.close()
    assert not errors,errors
print('PASS loopback HTTP entry, 3-crossing win, reload, undo, wait, hints, replay, download/import/rejection, keyboard close and touch (390 px). Cleared generated tide-3-1 in nine bells, replayed, exported and opened its next card.')
