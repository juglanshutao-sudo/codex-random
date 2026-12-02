"""Exercise the application over HTTP, including browser downloads and SVG import."""
import argparse
import functools
import json
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(QuietHandler,directory=ROOT))
    Thread(target=server.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{server.server_port}'
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        desktop=browser.new_context(viewport={'width':1366,'height':920},accept_downloads=True)
        page=desktop.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(base);page.wait_for_function('document.querySelectorAll(".thumb").length===4 && [...document.querySelectorAll(".thumb")].every(e => e.complete && e.naturalWidth>0)');page.evaluate('document.fonts.ready');page.screenshot(path=out/'desktop.png',full_page=True)
        windows=page.locator('.apartment').count();assert windows>50
        # Test a real on-canvas hit and carry the same address across times.
        room=page.locator('[data-room="3-0-0"]');room.click();name=page.locator('#dtitle').inner_text();assert '的窗' in name
        page.screenshot(path=out/'story.png');page.keyboard.press('Escape')
        for i in [0,1,2,3]:
            page.locator(f'[data-time="{i}"]').click();page.locator('[data-room="3-0-0"]').click();assert page.locator('#dtitle').inner_text()==name;assert len(page.locator('.storylines li.active').all())==1;page.keyboard.press('Escape')
        page.locator('#seed').fill('潮汐 & 南街');page.locator('#seed').press('Enter');assert page.locator('h1').inner_text()=='潮汐 & 南街'
        page.locator('#export').click();page.locator('.frame-list input[value="2"]').uncheck();page.locator('.frame-list input[value="1"]').check();page.locator('[data-action="save"]').click()
        page.screenshot(path=out/'export.png')
        with page.expect_download() as d:page.locator('[data-action="download"]').click()
        target=out/'edition.svg';d.value.save_as(target)
        root=ET.parse(target).getroot();ns={'s':'http://www.w3.org/2000/svg'};data=json.loads(root.find('s:metadata',ns).text)
        assert data['frames']==[0,1,3] and data['seed']=='潮汐 & 南街' and len(root.findall('s:svg',ns))==3
        assert len(root.findall('.//s:path',ns))>500 and root.find('.//s:script',ns) is None
        page.keyboard.press('Escape');page.locator('#shuffle').click();assert page.locator('h1').inner_text()!=data['seed'];page.locator('#library').click();page.locator('[data-open="0"]').click();assert page.locator('h1').inner_text()==data['seed'];page.reload();assert page.locator('h1').inner_text()==data['seed']
        phone=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce')
        p=phone.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(base);p.wait_for_function('document.querySelectorAll(".thumb").length===4 && [...document.querySelectorAll(".thumb")].every(e=> e.complete && e.naturalWidth>0)');p.evaluate('document.fonts.ready');p.screenshot(path=out/'mobile.png',full_page=True)
        assert p.evaluate('document.documentElement.scrollWidth===innerWidth');p.locator('[data-time="0"]').tap();p.locator('#read').tap();assert p.locator('#dialog').is_visible();p.locator('[data-action="next"]').tap();p.locator('#close').tap();p.locator('#library').tap();p.locator('#file').set_input_files(target);p.wait_for_function('document.querySelector("h1").textContent.includes("潮汐")');p.locator('#export').tap();assert [int(n.input_value()) for n in p.locator('.frame-list :checked').all()]==[0,1,3];p.locator('#close').tap();p.reload();assert p.locator('[data-time="3"]').get_attribute('aria-pressed')=='true'
        assert not errors,errors
        print(json.dumps({'desktop':'1366x920','phone':'390x844 touch / reduced motion','windows_default':windows,'times_tested':4,'download_panels':3,'download_bytes':target.stat().st_size,'saved_and_reopened':True,'imported_in_fresh_mobile_context':True,'mobile_document_overflow':False,'page_errors':errors},ensure_ascii=False,indent=2))
        browser.close()
    server.shutdown()

if __name__=='__main__':
    opts=argparse.ArgumentParser();opts.add_argument('--out',type=Path,default=ROOT/'evidence');run(opts.parse_args().out)
