"""Browser-level replay, score, persistence, responsive and keyboard checks."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
import tempfile
import os

root=Path(__file__).resolve().parents[1]
out=Path(os.environ.get('EVIDENCE',root/'evidence'))
out.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
with sync_playwright() as runtime, tempfile.TemporaryDirectory() as user:
    ctx=runtime.chromium.launch_persistent_context(user,executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox'],viewport={'width':1310,'height':850},device_scale_factor=1)
    page=ctx.pages[0]
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url,wait_until='networkidle')
    assert page.title().startswith('Tidal Council')
    assert page.locator('#watch').inner_text()=='WATCH 01 / 08' or '01 / 08' in page.locator('#watch').inner_text()
    page.screenshot(path=out/'desktop.png',full_page=True)
    page.locator('#guide').focus();page.keyboard.press('Enter')
    assert page.locator('dialog').is_visible()
    page.keyboard.press('Escape')
    page.get_by_role('button',name='Retain',exact=True).click()
    assert page.locator('#project').is_visible()
    expected=page.locator('#project').inner_text().split(' / ')[0]
    page.locator('#commit').click()
    assert page.locator('#score').inner_text()==expected
    print('Desktop: receive → score',expected,'→ reopen same autosave.')
    page.close()
    page=ctx.new_page();page.goto(url,wait_until='networkidle');page.on('pageerror',lambda e:errors.append(str(e)))
    assert '02 / 08' in page.locator('#watch').inner_text()
    page.locator('#history').click()
    assert page.locator('tbody tr').count()==1
    page.locator('#close').click()
    for _ in range(7): page.locator('#commit').click()
    assert page.locator('#finished').is_visible()
    page.screenshot(path=out/'terminal.png',full_page=True)
    page.locator('#history').click();assert page.locator('tbody tr').count()==8
    page.locator('#close').click()
    print('Terminal:',page.locator('#instruction').inner_text())
    page.locator('#replay').click()
    assert page.locator('#score').inner_text()=='0'
    assert '1847' in page.locator('#seed').inner_text()
    page.locator('#new').click();page.locator('#chosen-seed').fill('42');page.locator('#new-form button').click()
    assert '0042' in page.locator('#seed').inner_text()
    print('Desktop: guide via keyboard, history 1 and 8 rows, seed replay and replacement passed.')
    ctx.close()
    browser=runtime.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True,reduced_motion='reduce')
    page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url,wait_until='networkidle')
    assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
    page.get_by_role('button',name='Drain',exact=True).tap()
    page.screenshot(path=out/'mobile.png',full_page=True)
    page.locator('#commit').tap()
    assert '02 / 08' in page.locator('#watch').inner_text()
    page.locator('#history').tap();assert page.locator('tbody tr').count()==1
    assert not errors,errors
    print('Mobile 390 × 844: touch drain, commit, history, no horizontal overflow. JS errors:',errors)
    print('Browser:',browser.version)
    browser.close()
server.shutdown()
