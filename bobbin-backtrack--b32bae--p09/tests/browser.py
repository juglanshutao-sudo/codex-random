"""End-to-end offline workbook checks; run from the project root."""
import json, tempfile, shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'evidence'
def open_sample(p, name):
    p.locator('#library').click()
    p.locator('[data-sample="'+name+'"]').click()

with ThreadingHTTPServer(('127.0.0.1',48109),partial(SimpleHTTPRequestHandler,directory=str(ROOT))) as server, sync_playwright() as driver, tempfile.TemporaryDirectory() as temp:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=driver.chromium.launch(executable_path=shutil.which('chromium') or None,
        args=['--no-sandbox','--disable-dev-shm-usage'])
    p=browser.new_page(viewport={'width':1380,'height':1010},device_scale_factor=1)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto('http://127.0.0.1:48109/index.html',wait_until='load')
    p.evaluate('document.fonts.ready')
    assert p.locator('#candidates button').count()==2
    p.screenshot(path=out/'desktop.png',full_page=True)
    p.locator('#checkNext').click()
    p.locator('#value').select_option('B')
    p.locator('#commitCheck').click()
    assert p.locator('#candidates button').count()==1
    p.locator('#inspectOnly').click()
    assert p.locator('.cards li').count()==5
    assert '右压左' in p.locator('.cards').inner_text()
    p.emulate_media(media='print')
    p.pdf(path=out/'reverse-card.pdf',format='A4',print_background=True)
    p.emulate_media(media='screen')
    p.locator('#save').click()
    with p.expect_download() as event: p.locator('#download').click()
    exported=Path(temp)/'case.json'
    event.value.save_as(exported)
    assert len(json.loads(exported.read_text())['observations'])==5
    open_sample(p,'mono')
    assert p.locator('#candidates button').count()==6
    assert '无法继续区分' in p.locator('#advice').inner_text()
    p.locator('#recall').click();p.locator('[data-saved="0"]').click()
    assert p.locator('#candidates button').count()==1
    p.locator('#file').set_input_files(exported)
    p.wait_for_function("document.getElementById('status').textContent.includes('已导入')")
    assert p.locator('#candidates [data-history="1"]').count()==1
    p.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"schema":"wrong"}'})
    p.wait_for_function("document.getElementById('status').textContent.includes('导入失败')")
    assert p.locator('#candidates [data-history="1"]').count()==1
    p.locator('[data-remove]').click()
    assert p.locator('#candidates button').count()==2
    p.locator('#tail0').select_option('id/A')
    assert '无法解释' in p.locator('#resultTitle').inner_text()
    p.locator('#tail0').select_option('id/D')
    assert p.locator('#candidates button').count()==2
    p.locator('#setup').click();p.locator('#design').click()
    p.locator('#pins').fill('坏 | 1 | CX');p.locator('#apply').click()
    assert 'C 或 T' in p.locator('#err').inner_text()
    p.locator('#close').click()
    open_sample(p,'six');assert p.locator('#candidates button').count()==2
    p.locator('#checkNext').click()
    p.locator('#value').select_option('无交叉');p.locator('#commitCheck').click()
    assert p.locator('[data-history="3"]').count()==1
    p.locator('#setup').click();p.locator('#visibility').click()
    p.locator('#newStep').select_option('2');p.locator('#newMode').select_option('direction')
    p.locator('#newSlot').select_option('2');p.locator('#addCheck').click();p.locator('#apply').click()
    p.locator('#manual').click()
    assert p.locator('#which option').count()==3
    p.locator('#close').click()
    open_sample(p,'double')
    p.set_viewport_size({'width':390,'height':844});p.evaluate('window.scrollTo(0,0)')
    assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
    p.screenshot(path=out/'narrow.png',full_page=True)
    p.locator('#checkNext').click();p.locator('#value').select_option('C');p.locator('#commitCheck').click()
    p.locator('#inspectOnly').click();assert p.locator('#undo').is_visible()
    assert '漏第 5 步 C' in p.locator('#undoTitle').inner_text()
    assert not errors,errors
    print(json.dumps({'flow':'double → B → undo → save → export → mono → recall → import → reject invalid → retract → contradiction → restore → invalid script → six-line crossing → add available crossing → mobile C','desktop':'1380x1010','mobile':'390x844','pageErrors':errors,'result':'PASS'},ensure_ascii=False,indent=2))
    browser.close()
