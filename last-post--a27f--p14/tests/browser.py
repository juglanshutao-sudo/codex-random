"""Reproducible localhost browser evidence. Requires Python Playwright and Chromium."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import argparse,shutil,json,tempfile
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
opts=argparse.ArgumentParser();opts.add_argument('--prefix',default='final');args=opts.parse_args()
http=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=http.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{http.server_port}/'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    desktop=browser.new_page(viewport={'width':1366,'height':960},device_scale_factor=1)
    errors=[];desktop.on('pageerror',lambda err:errors.append(str(err)));desktop.goto(url);desktop.locator('h2').wait_for()
    desktop.screenshot(path=str(root/'evidence'/f'{args.prefix}-desktop.png'))
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce');mobile.goto(url)
    mobile.locator('h2').wait_for();mobile.screenshot(path=str(root/'evidence'/f'{args.prefix}-mobile.png'))
    assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
    desktop.get_by_role('button',name='玩法说明').click();desktop.get_by_role('button',name='回到邮班').click()
    desktop.locator('[data-view=schedule]').click();assert desktop.locator('tbody tr').count()==8
    desktop.locator('[data-view=desk]').click()
    ids=['ride-postquay','give-fast','ride-quaypress','give-fast','ride-presslight','give-fast']
    for i,action in enumerate(ids):
        desktop.locator(f'[data-act="{action}"]').click()
        if i==1:
            desktop.reload();assert desktop.locator('.digits').inner_text()=='23:43'
    assert desktop.locator('h2').inner_text()=='最后一枚邮戳'
    desktop.screenshot(path=str(root/'evidence'/f'{args.prefix}-ending.png'))
    desktop.locator('[data-replay=active]').click()
    for action in ids:desktop.locator('#next').click()
    assert desktop.locator('h2').inner_text()=='最后一枚邮戳'
    desktop.locator('#prev').click();assert desktop.locator('.digits').inner_text()=='00:02'
    desktop.locator('#leave').click();assert desktop.locator('.journal li').count()==6
    desktop.locator('#restart').click();desktop.locator('#cancel').click();assert desktop.locator('.journal li').count()==6
    desktop.locator('#restart').click();desktop.locator('#accept').click();assert desktop.locator('.digits').inner_text()=='23:34'
    desktop.locator('[data-view=journal]').click();desktop.locator('[data-replay=archive]').click();desktop.locator('#next').click()
    assert desktop.locator('.digits').inner_text()=='23:41';desktop.reload();assert desktop.locator('.digits').inner_text()=='23:34'
    mobile.locator('[data-act=ride-postquay]').tap();assert mobile.locator('.digits').inner_text()=='23:41'
    assert mobile.locator('.urgency').is_visible()
    assert '将错过铅字房签收' in mobile.locator('[data-act=give-slow]').inner_text()
    mobile.locator('[data-act=give-slow]').scroll_into_view_if_needed()
    mobile.screenshot(path=str(root/'evidence'/f'{args.prefix}-choice.png'))
    mobile.locator('[data-act=give-slow]').tap();assert mobile.locator('h2').inner_text()=='灯已挂回船头'
    mobile.locator('[data-view=journal]').tap()
    with tempfile.TemporaryDirectory() as tmp:
        with mobile.expect_download() as downloaded:mobile.locator('#export-log').tap()
        file=Path(tmp)/'portable.json';downloaded.value.save_as(file)
        assert json.loads(file.read_text())['log']==['ride-postquay','give-slow']
        desktop.locator('[data-view=journal]').click()
        desktop.locator('#log-file').set_input_files(file)
        desktop.locator('#cancel').click();assert desktop.locator('.digits').inner_text()=='23:34'
        desktop.locator('#log-file').set_input_files(file);desktop.locator('#accept').click()
        assert desktop.locator('.digits').inner_text()=='23:46'
        desktop.reload();assert desktop.locator('h2').inner_text()=='灯已挂回船头'
        desktop.locator('[data-view=journal]').click()
        desktop.locator('#log-file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"format":"last-post/1","log":["alien"]}'})
        desktop.get_by_text('无法载入这个文件。',exact=False).wait_for()
        assert desktop.locator('.journal li').count()==2
    desktop.keyboard.press('Tab');assert desktop.evaluate("document.activeElement.tagName==='BUTTON'")
    assert not errors,errors
    print('PASS fresh desktop/mobile, schedule, modal, all three delivered, midshift reload, exact transfer, replay ±1, restart cancellation/confirmation, archived replay with live state preserved, touch, keyboard, mobile transfer forecast, cross-device file export/import, malformed import isolation and no page errors')
    browser.close()
http.shutdown()
