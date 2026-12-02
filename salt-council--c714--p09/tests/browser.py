"""Exercise the game in Chromium. Run from the project root."""
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import json, os, shutil
from playwright.sync_api import sync_playwright
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
@contextmanager
def site():
    with ThreadingHTTPServer(('127.0.0.1',0),Quiet) as srv:
        Thread(target=srv.serve_forever,daemon=True).start()
        try: yield f'http://127.0.0.1:{srv.server_port}/index.html'
        finally: srv.shutdown()
def run():
    with site() as url, sync_playwright() as pw:
        opts={'executable_path':os.environ.get('CHROMIUM_PATH') or shutil.which('chromium')} if os.environ.get('CHROMIUM_PATH') or shutil.which('chromium') else {}
        br=pw.chromium.launch(headless=True,args=['--no-sandbox'],**opts)
        desktop=br.new_context(viewport={'width':1440,'height':980},device_scale_factor=1)
        p=desktop.new_page(); errors=[]
        p.on('pageerror',lambda exc:errors.append(str(exc)))
        p.goto(url);p.locator('.mapSurface img').evaluate('(i)=>i.decode()')
        p.screenshot(path='evidence/desktop.png',full_page=True)
        p.get_by_role('button',name='Field guide').click()
        assert p.get_by_role('heading',name='Earn the charter').is_visible()
        p.keyboard.press('Escape')
        p.locator('.pin.flush').click()
        assert p.locator('.act[data-act="flush"]').get_attribute('aria-pressed')=='true'
        p.get_by_text('Preview this order').click()
        assert p.locator('.preview p').is_visible()
        for action in ['draw','draw','draw','flush','flush','flush']:
            p.locator('.act[data-act="'+action+'"]').click()
            p.get_by_role('button',name='Issue order').click()
        assert p.get_by_role('heading',name='A green inheritance').is_visible()
        p.reload();assert p.get_by_role('heading',name='A green inheritance').is_visible()
        p.screenshot(path='evidence/ending.png',full_page=True)
        p.get_by_role('button',name='Read season ledger').click()
        with p.expect_download() as dl: p.get_by_role('button',name='Export season').click()
        dl.value.save_as('demo/green-inheritance.json')
        p.get_by_role('button',name='Replay orders').click()
        p.get_by_role('button',name='Next week').click()
        assert 'week 2 / 6' in p.locator('#dialogBody').inner_text().lower()
        p.keyboard.press('Escape'); p.get_by_role('button',name='Retry this seed').click()
        for _ in range(6):
            p.locator('.act[data-act="draw"]').click();p.get_by_role('button',name='Issue order').click()
        assert p.get_by_role('heading',name='The empty granary').is_visible()
        p.get_by_role('button',name='Read season ledger').click()
        p.locator('#file').set_input_files('demo/green-inheritance.json')
        p.get_by_role('button',name='Restore season').click()
        assert p.get_by_role('heading',name='A green inheritance').is_visible()
        mobile=br.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
        m=mobile.new_page();m.goto(url);m.locator('.mapSurface img').evaluate('(i)=>i.decode()')
        m.screenshot(path='evidence/mobile.png',full_page=True)
        assert m.evaluate('document.documentElement.scrollWidth===innerWidth')
        m.locator('.act[data-act="mend"]').tap();m.get_by_role('button',name='Issue order').tap()
        assert m.get_by_text('Week 02',exact=True).is_visible()
        m.reload();assert m.get_by_text('Week 02',exact=True).is_visible()
        assert not errors,errors
        print(json.dumps({'browser':br.version,'desktop':'1440x980','mobile':'390x844','map_selection':True,'guide_escape':True,'order_preview':True,'winning_sequence':'A green inheritance','losing_sequence':'The empty granary','download_restore':True,'replay_step':2,'mobile_reload_week':2,'horizontal_overflow':False,'page_errors':errors},indent=2))
        br.close()
if __name__=='__main__':run()
