"""One tab cannot restore a torn ticket by confirming a stale action in another."""
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright,expect
import json
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with ThreadingHTTPServer(('127.0.0.1',0),Quiet) as server,sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    ctx=browser.new_context()
    url=f'http://127.0.0.1:{server.server_port}/'
    a=ctx.new_page();a.goto(url);a.locator('[data-to="ledger"]').click()
    b=ctx.new_page();b.goto(url);b.locator('#pin').click()
    a.locator('#undo').click();a.locator('#accept').click()
    expect(a.locator('#counter')).to_have_text('1 / 2 联')
    b.wait_for_timeout(150)
    status={'stalePinDialog':b.locator('#modal').is_visible(),'a':a.locator('#counter').inner_text(),'b':b.locator('#counter').inner_text()}
    if status['stalePinDialog']:
        b.locator('#accept').click();b.wait_for_timeout(150)
    a.reload();status['afterReload']=a.locator('#counter').inner_text()
    print(json.dumps(status,ensure_ascii=False),flush=True)
    assert not status['stalePinDialog'] and status['afterReload']=='1 / 2 联'
    b.locator('[data-to="shop"]').click();expect(a.locator('#chapter')).to_have_text('试音用的是乘法表。')
    a.locator('#undo').click();a.locator('#accept').click()
    expect(b.locator('#counter')).to_have_text('0 / 2 联')
    expect(b.locator('#factCount')).to_have_text('2 件')
    print('Last ticket and both testimonies synchronized in both tabs.')
    browser.close()
