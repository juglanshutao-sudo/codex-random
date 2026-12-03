"""Offline UI run using a temporary localhost server. Optional screenshots go into the specified directory."""
import argparse
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--screenshots', type=Path)
args = parser.parse_args()
if args.screenshots:
    args.screenshots.mkdir(parents=True, exist_ok=True)

def snap(page, name):
    if args.screenshots:
        page.screenshot(path=str(args.screenshots / (name+'-v3.png')))

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:%d/'%server.server_port
with TemporaryDirectory() as temp, sync_playwright() as playwright:
    browser=playwright.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    p=browser.new_page(viewport={'width':1332,'height':930})
    errors=[];p.on('pageerror',lambda error:errors.append(str(error)))
    p.goto(url);p.wait_for_selector('#choices button')
    def check_note(page):
        return page.evaluate('() => {const p=document.getElementById("level-note"),r=p.getBoundingClientRect();return document.elementFromPoint(r.left+8,r.bottom-2)===p;}')
    assert check_note(p)
    snap(p,'desktop')
    p.get_by_role('button',name='选择 B1',exact=True).click()
    assert 'R1、B2、R2、B3' in p.locator('#forecast-body').inner_text()
    snap(p,'preview')
    p.locator('#explore').click()
    assert '原选 B1 · 红方胜 / 2 手' in p.locator('#branches').inner_text()
    assert '对照 B2 · 蓝方胜 / 9 手' in p.locator('#branches').inner_text()
    p.get_by_role('button',name='下一手').click()
    assert p.locator('#turn').inner_text()=='推演终局 · 红方胜'
    p.locator('[data-branch="1"]').click();snap(p,'variation')
    for _ in range(8): p.get_by_role('button',name='下一手').click()
    assert p.locator('#turn').inner_text()=='推演终局 · 蓝方胜'
    p.locator('#action').click()
    assert p.locator('#turn-no').inner_text()=='第 1 手' and p.locator('#action').inner_text()=='确认剪下 B1'
    assert p.evaluate("JSON.parse(localStorage.getItem('tideline-game-v1')).moves")==[]
    p.get_by_role('button',name='确认剪下 B1').click()
    p.wait_for_function("document.querySelector('#turn').textContent==='红方胜出'")
    snap(p,'after')
    # Return from the complete two-ply loss to the previous human decision.
    p.locator('#undo').click();assert p.locator('#turn-no').inner_text()=='第 1 手'
    assert p.locator('#choices button').count()==5
    p.locator('#choices button').first.click();p.locator('#action').click()
    # Cancel the queued reply before its timer fires.
    p.locator('#undo').click();p.wait_for_timeout(800)
    assert p.locator('#turn-no').inner_text()=='第 1 手'
    p.reload();assert p.locator('#undo').is_disabled()
    p.locator('#choices button').first.click();p.locator('#action').click()
    p.wait_for_function("document.querySelector('#turn').textContent==='红方胜出'")
    p.reload();assert p.locator('#turn').inner_text()=='红方胜出'
    p.locator('#book').click();assert p.locator('.recordrow').count()==3
    with p.expect_download() as dl:
        p.locator('#export').click()
    download=Path(temp)/'record.json';dl.value.save_as(download)
    assert json.loads(download.read_text())['moves']==['B1','R3']
    p.locator('.recordrow').nth(1).click();assert p.locator('#turn').inner_text()=='棋谱回放'
    p.get_by_role('button',name='上一手').focus();p.keyboard.press('Enter')
    assert p.evaluate('document.activeElement.textContent')=='下一手'
    assert p.locator('#forecast-body').inner_text()=='初始局面'
    p.get_by_role('button',name='下一手').click();assert 'R1、B2、R2、B3' in p.locator('#forecast-body').inner_text()
    p.locator('#action').click();p.locator('#book').click()
    p.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"format":"unknown"}'})
    p.wait_for_function("document.querySelector('#load-status').textContent.includes('载入失败')")
    p.locator('#file').set_input_files(str(root/'evidence/sample-record.json'))
    p.wait_for_function("document.querySelector('#turn').textContent==='蓝方胜出'")
    p.locator('#action').click();assert p.locator('#turn').inner_text()=='蓝方落剪'
    p.locator('#settings').click();p.get_by_label('同机双人').check();p.get_by_label('红先').check();p.locator('#apply').click()
    assert p.locator('#turn').inner_text()=='红方落剪'
    p.locator('#diagram [data-edge]').first.focus();p.keyboard.press('Enter')
    assert p.locator('#action').is_enabled()
    p.locator('#action').click();p.locator('#undo').click()
    assert p.locator('#turn').inner_text()=='红方落剪' and p.locator('#undo').is_disabled()
    p.locator('#choices button').first.click();p.locator('#action').click()
    p.locator('#restart').click();p.locator('#keep').click()
    assert '第 2 手' in p.locator('#turn-no').inner_text()
    p.locator('#atlas button').nth(2).click();p.locator('#agree').click()
    assert '双锚峡' in p.locator('#level-name').inner_text()
    p.locator('#how').click();p.keyboard.press('Escape');assert not p.locator('#modal').is_visible()
    m=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
    m.goto(url);m.wait_for_selector('#choices button');snap(m,'mobile')
    assert m.evaluate('document.documentElement.scrollWidth')==390 and check_note(m)
    m.locator('#choices button').first.tap();assert m.locator('#action').is_enabled()
    m.locator('#explore').tap();m.locator('[data-branch="1"]').tap()
    assert '蓝方胜 / 9 手' in m.locator('[aria-pressed=true][data-branch]').inner_text()
    snap(m,'mobile-variation')
    # Computer starts as red, undo may never erase its opening.
    p.locator('#settings').click();p.get_by_label('电脑对手').check();p.get_by_label('红先').check();p.locator('#apply').click()
    p.wait_for_function("document.querySelector('#turn-no').textContent==='第 2 手'")
    assert p.locator('#undo').is_disabled()
    base=p.evaluate("JSON.parse(localStorage.getItem('tideline-game-v1')).moves")
    p.locator('#choices button').first.click();p.locator('#action').click();p.locator('#undo').click()
    p.wait_for_timeout(800)
    assert p.evaluate("JSON.parse(localStorage.getItem('tideline-game-v1')).moves")==base
    assert p.locator('#turn').inner_text()=='蓝方落剪'
    assert not errors, errors
    browser.close()
server.shutdown()
print('OK desktop, phone, tap, keyboard, labelled preview, machine reply, ending, restart, restore, replay navigation, JSON round trip, invalid input, local opponent and first colour; undo terminal, queued reply, red-first human/CPU and replay keyboard focus; both counterfactual endings and unchanged live record, including touch.')
