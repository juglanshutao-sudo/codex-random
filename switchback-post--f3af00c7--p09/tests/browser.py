"""Serve from an interior URL and exercise visible desktop/phone controls.
Usage: python tests/browser.py [--capture]; set CHROMIUM for a custom binary."""
import argparse
import json
import os
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--capture',action='store_true');opts=parser.parse_args()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',43109),partial(Quiet,directory=str(root.parent)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'+quote(root.name)+'/'
def optimal(id):return json.loads((root/'examples'/f'{id}-optimal.json').read_text())
try:
 with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1344,'height':900},device_scale_factor=1)
    errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
    page.on('response',lambda r:errors.append(f'{r.status} {r.url}') if r.status>=400 else None)
    page.goto(url);page.wait_for_selector('#pad button')
    keymap='qweasdzxc'
    for i,(ax,ay) in enumerate(optimal('salt')['actions']):
        page.keyboard.press(keymap[(ay+1)*3+ax+1])
        if i==3 and opts.capture:page.screenshot(path=root/'evidence'/'desktop-play.png')
    assert '已投递' in page.locator('#message').inner_text()
    page.reload();assert '已投递' in page.locator('#message').inner_text()
    page.locator('#own').click();page.locator('#next').click()
    assert page.locator('#count').inner_text()=='1'
    page.locator('#return').click();page.locator('#reset').click()
    page.locator('#paper summary').click();page.locator('#points').fill('2,9\n9,9')
    page.locator('#load').click();assert '失败' in page.locator('#inputMsg').inner_text()
    page.locator('#points').fill('2,9\n1,9\n-1,9');page.locator('#load').click()
    assert '越界' in page.locator('#message').inner_text()
    with page.expect_download() as dl:page.locator('#copy').click()
    assert Path(dl.value.path()).read_text()=='2,9\n1,9\n-1,9\n'
    page.locator('#course').select_option('exchange');page.locator('#show').click()
    for _ in optimal('exchange')['actions']:page.locator('#next').click()
    assert '已投递' in page.locator('#message').inner_text()
    page.locator('#return').click();assert page.locator('#count').inner_text()=='0'
    # Establish an actual 20-stroke personal best, then keep a 2-stroke live run.
    exchange=optimal('exchange')
    for ax,ay in [[0,0]]+exchange['actions']:page.keyboard.press(keymap[(ay+1)*3+ax+1])
    assert '个人最佳 20 笔' in page.locator('#record').inner_text()
    assert '已投递' in page.locator('#message').inner_text()
    page.locator('#reset').click()
    for ax,ay in exchange['actions'][:2]:page.keyboard.press(keymap[(ay+1)*3+ax+1])
    def archive():return page.evaluate("localStorage.getItem('switchback-post.1.exchange')")
    before_practice=archive()
    page.locator('#show').click()
    for _ in range(12):page.locator('#next').click()
    page.locator('#fork').click()
    assert '12 笔分岔' in page.locator('#practiceName').inner_text()
    page.keyboard.press('a')  # (−1,0) from (12,13) with velocity (4,0)
    assert '参照第 13 笔 (15, 12)，练习 (15, 13)' in page.locator('#referencePoint').inner_text()
    if opts.capture:page.screenshot(path=root/'evidence'/'branch-practice.png',full_page=True)
    with page.expect_download() as fork_export:page.locator('#copy').click()
    assert fork_export.value.suggested_filename=='exchange-practice-points.txt'
    exported=Path(fork_export.value.path()).read_text()
    branch=[list(map(int,line.split(','))) for line in exported.splitlines()]
    assert branch==exchange['points'][:13]+[[15,13]]
    if opts.capture:(root/'evidence'/'branch-points.txt').write_text(exported)
    page.locator('#retry').click()
    for ax,ay in exchange['actions'][12:]:page.keyboard.press(keymap[(ay+1)*3+ax+1])
    assert '已投递' in page.locator('#message').inner_text() and page.locator('#count').inner_text()=='19'
    assert '个人最佳 20 笔' in page.locator('#record').inner_text() and archive()==before_practice
    page.locator('#leave').click()
    assert page.locator('#scrubmark').inner_text()=='12 / 19 笔'
    page.locator('#return').click()
    assert page.locator('#count').inner_text()=='2'
    page.locator('#own').click();page.locator('#next').click();page.locator('#fork').click()
    page.keyboard.press('s');page.reload()
    assert archive()==before_practice and page.locator('#count').inner_text()=='2'
    assert '个人最佳 20 笔' in page.locator('#record').inner_text()
    print('Branch: live 2-stroke run / 20-stroke PB; fork optimal at 12; alternate (15,13) vs (15,12); exported 14 points; finish practice in 19; original save byte-identical after return and reload. PASS')
    phone=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce').new_page()
    phone.goto(url);phone.locator('#pad button').nth(5).tap()
    assert phone.locator('#count').inner_text()=='0'
    assert '(3, 9)' in phone.locator('#forecastText').inner_text()
    phone.locator('#cancel').tap()
    assert not phone.locator('#forecast').is_visible() and phone.locator('#count').inner_text()=='0'
    for ax,ay in optimal('salt')['actions']:
        before=int(phone.locator('#count').inner_text())
        phone.locator('#pad button').nth((ay+1)*3+ax+1).tap()
        assert int(phone.locator('#count').inner_text())==before
        if before==2 and opts.capture:phone.screenshot(path=root/'evidence'/'mobile-preview.png',full_page=True)
        phone.locator('#confirm').tap()
        assert int(phone.locator('#count').inner_text())==before+1
    assert '已投递' in phone.locator('#message').inner_text()
    assert phone.evaluate('document.documentElement.scrollWidth <= innerWidth')

    page.goto(url+'print.html');assert page.locator('.paper').count()==6

    assert not errors,errors
    print('Browser: keyboard winning route, reload, replay, failed input, crash, download, 19-step playback, touch preview/cancel/confirm and 7-step mobile finish, six print sheets. PASS')
    browser.close()
finally:server.shutdown()
