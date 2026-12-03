"""Exercise the offline UI. Run from the project root with Chromium + Playwright."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import argparse
import tempfile
import json
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
root = Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description='重跑原版交互回归，生成新的本机证据')
parser.add_argument('--output',type=Path,help='写入新截图和局谱的目录')
args=parser.parse_args()
evidence=args.output or Path(tempfile.mkdtemp(prefix='induction-recheck-'))
evidence.mkdir(parents=True,exist_ok=True)
print('重跑输出:', evidence)
server=ThreadingHTTPServer(('127.0.0.1', 4442), partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', headless=True, args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-zygote','--disable-crash-reporter'])
    page = browser.new_page(viewport={'width':1360,'height':850}, device_scale_factor=1)
    errors=[]
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto('http://127.0.0.1:4442/')
    page.evaluate("document.fonts.ready")
    page.screenshot(path=evidence/'v1-desktop.png',full_page=True)
    def play(card):
        page.get_by_role('button',name='试出 '+card,exact=True).click()
        print(page.locator('#message').inner_text())
    def claim(rule):
        page.select_option('#rule',label=rule)
        page.click('#claim')
        page.click('#confirm')
    play('日轮 1')
    play('日轮 2')
    claim('点数逆行')
    assert page.get_by_role('heading',name='规则已破译').is_visible()
    assert '证据已唯一锁定' in page.locator('#modal').inner_text()
    won=page.evaluate('JSON.parse(localStorage.getItem("orrery.induction.line.1"))')
    (evidence/'win.json').write_text(json.dumps(won,indent=2)+'\n')
    page.click('#read')
    for _ in range(3): page.click('#next')
    assert page.locator('#next').is_disabled()
    print(page.locator('#modal').inner_text())
    page.click('#close')
    page.reload()
    assert '已破译' in page.locator('#message').inner_text()
    page.click('#new');page.click('#same');page.locator('#deal button').last.click()
    claim('星纹顺行')
    assert page.get_by_role('heading',name='裁判给出了反例').is_visible()
    print(page.locator('#modal').inner_text())
    page.click('#revise')
    claim('星纹逆行')
    assert page.get_by_role('heading',name='裁定印已用尽').is_visible()
    lost=page.evaluate('JSON.parse(localStorage.getItem("orrery.induction.line.1"))')
    (evidence/'loss.json').write_text(json.dumps(lost,indent=2)+'\n')
    page.click('#close')
    page.set_viewport_size({'width':390,'height':844})
    page.evaluate('localStorage.clear()');page.reload()
    page.screenshot(path=evidence/'v1-mobile.png',full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    play('日轮 3')
    assert '通过' in page.locator('#message').inner_text()
    page.get_by_role('button',name='核对全部规则').click()
    page.locator('summary').nth(7).click()
    page.locator('details').nth(7).get_by_role('button').click()
    assert page.locator('#rule').input_value()=='7'
    page.locator('#rule').press('Tab');assert page.locator('#claim').evaluate('el=>el===document.activeElement')
    page.locator('#claim').press('Enter');page.locator('#dialog').press('Escape')
    assert not page.locator('#dialog').is_visible()
    assert not errors,errors
    print('Win, loss, restart, restore, step replay, mobile trial & rule selection, keyboard submit/cancel passed. No page errors.')
    browser.close()
