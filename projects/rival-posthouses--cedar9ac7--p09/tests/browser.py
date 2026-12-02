"""Exercise the public browser UI; write screenshots and real exported replay."""
import argparse,json,os,shutil,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
def run(out,version):
    out.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    address='http://127.0.0.1:'+str(server.server_port)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM',shutil.which('chromium')),args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1366,'height':900},reduced_motion='reduce',accept_downloads=True)
        page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(address);page.evaluate('document.fonts.ready')
        def plus(i): return page.locator('[data-i="'+str(i)+'"][data-step="1"]')
        for i in (0,0,0,0,1,1,2):plus(i).click()
        page.reload();assert page.locator('#bid-0').inner_text()=='4'
        page.screenshot(path=out/(version+'-desktop.png'))
        page.locator('#rules').focus();page.keyboard.press('Enter');assert page.locator('dialog').is_visible()
        page.keyboard.press('Escape');assert not page.locator('dialog').is_visible()
        page.locator('#advance').click()
        assert '本班揭单' in page.locator('#stage-title').inner_text()
        page.reload();assert '本班揭单' in page.locator('#stage-title').inner_text()
        page.screenshot(path=out/(version+'-reveal.png'))
        for shift in range(2,7):
            page.locator('#advance').click()
            for i in [(shift+j)%3 for j in range(7)]:
                if plus(i).is_enabled():plus(i).click()
            page.locator('#advance').click()
        page.locator('#advance').click()
        assert '6 / 6' in page.locator('#dlg-body').inner_text()
        page.locator('#prev').click()
        assert '5 / 6' in page.locator('#dlg-body').inner_text()
        with page.expect_download() as event:page.locator('#export').click()
        export=out/(version+'-replay.json');event.value.save_as(export)
        dat=json.loads(export.read_text());assert len(dat['bids'])==6
        wanted=[str(v).zfill(2) for v in dat['report']['delivered']]
        assert wanted==[page.locator('#you').inner_text(),page.locator('#them').inner_text()]
        page.locator('#again').click();assert page.locator('#you').inner_text()=='00'
        page.locator('#setup').click()
        page.locator('#import').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{'})
        assert 'JSON' in page.locator('#error').inner_text()
        page.locator('#import').set_input_files(str(export));page.wait_for_selector('dialog',state='hidden')
        assert wanted==[page.locator('#you').inner_text(),page.locator('#them').inner_text()]
        ctx.close()
        phone=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
        m=phone.new_page();m.goto(address);m.evaluate('document.fonts.ready')
        for i in (0,0,0,0,1,1,2):m.locator(f'[data-i="{i}"][data-step="1"]').tap()
        m.screenshot(path=out/(version+'-mobile.png'))
        measurements={}
        for w in (320,360,390,641,810,1024,1366):
            m.set_viewport_size({'width':w,'height':844})
            measurements[w]=m.evaluate('document.documentElement.scrollWidth')
            assert measurements[w]==w
        assert errors==[]
        print(json.dumps({'version':version,'scores':wanted,'rounds':len(dat['bids']),'errors':errors,'widths':measurements},ensure_ascii=False))
        browser.close(); server.shutdown()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--version',default='final');a=p.parse_args();run(a.output,a.version)
