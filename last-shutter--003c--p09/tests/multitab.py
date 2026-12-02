"""Reproduce stale-tab writes in a real shared Chromium profile."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for mode, mute_events in [('Live sync',False),('Delayed events',True),('IndexedDB fallback',True)]:
        context=browser.new_context()
        if mode=='IndexedDB fallback':
            context.add_init_script("Object.defineProperty(navigator,'locks',{value:undefined})")
        a=context.new_page()
        b=context.new_page()
        if mute_events:
            # Simulate suspended delivery in the second tab while its old board is displayed.
            b.add_init_script("""['storage','focus','pageshow'].forEach(type =>
              window.addEventListener(type,e=>e.stopImmediatePropagation(),true));""")
        a.goto(url)
        b.goto(url)
        if mute_events:
            b.locator('#advice').click()
        a.locator('[data-n="8"]').click()
        a.locator('#action').click()
        expect(a.locator('#instruction')).to_have_text('Roll two dice')
        if mute_events:
            expect(b.locator('#instruction')).to_have_text('Make a total of 8')
            b.get_by_role('button',name='Select 3 + 5',exact=True).click()
            expect(b.locator('dialog')).not_to_be_visible()
            expect(b.locator('#storage-note')).to_contain_text('another tab')
        else:
            expect(b.locator('#instruction')).to_have_text('Roll two dice')
            b.evaluate("""document.querySelector('[data-n="3"]').click()""")
        a.reload()
        expect(a.locator('#instruction')).to_have_text('Roll two dice')
        expect(b.locator('[data-n="8"]')).to_be_disabled()
        b.locator('#action').click()
        expect(b.locator('#target')).to_have_text('9')
        a.reload()
        expect(a.locator('#target')).to_have_text('9')
        print(f'{mode}: closure survives attempted stale selection; both tabs resume on roll 9.')
        context.close()
    browser.close()
server.shutdown()
