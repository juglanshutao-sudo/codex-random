"""Run the released page with Chromium and use its typing, axis and download controls."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
import hashlib, os, shutil

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def run():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=ROOT))
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/index.html'
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),
                             args=['--no-sandbox'])
        print('Chromium',b.version)
        ctx=b.new_context(viewport={'width':1280,'height':900})
        p=ctx.new_page()
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(url)
        p.evaluate('document.fonts.ready')
        assert p.evaluate('document.fonts.check("24px Meter")')
        p.screenshot(path=ROOT/'evidence/desktop.png')
        p.locator('#typeText').fill('BAY 08\nNORTH')
        s=p.locator('#axis')
        s.focus()
        s.press('Home')
        assert p.locator('#value').inner_text()=='000'
        small=p.locator('h1').screenshot()
        s.press('End')
        assert p.locator('#value').inner_text()=='100'
        large=p.locator('h1').screenshot()
        assert small!=large
        assert p.locator('.proof p').all_text_contents()==['BAY 08 NORTH']*3
        p.screenshot(path=ROOT/'evidence/desktop-adjusted.png')
        for link,filename in [('.download','fonts/MeterType-Variable.ttf'),('#compare a','proofs/Meter-Type-Proofs.pdf')]:
            with p.expect_download() as dl:
                p.locator(link).click()
            path=Path(tmp)/dl.value.suggested_filename
            dl.value.save_as(path)
            assert digest(path)==digest(ROOT/filename)
            print('Downloaded',filename,digest(path)[:16])
        p.locator('#typeText').fill('É中')
        assert 'É 中' in p.locator('#message').inner_text()
        p.locator('#typeText').fill(' ')
        assert p.locator('h1').inner_text()=='METER\nTYPE'
        for width in [320,390,768,1280]:
            p.set_viewport_size({'width':width,'height':844})
            p.locator('#typeText').fill('W'*60)
            p.wait_for_function('document.querySelector("h1").scrollHeight <= document.querySelector(".display").clientHeight')
            assert p.locator('.controls').bounding_box()['y'] < 570
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        mobile=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=1,
                             is_mobile=True, has_touch=True)
        m=mobile.new_page()
        m.goto(url)
        m.evaluate('document.fonts.ready')
        m.locator('#axis').tap(position={'x':240,'y':17})
        assert m.locator('#value').inner_text()!='045'
        m.screenshot(path=ROOT/'evidence/mobile.png')
        assert not errors,errors
        print('Passed keyboard endpoint raster change, touch slider, live proofs, fallback warning, blank recovery and stable live preview at four layout widths.')
        b.close()
    server.shutdown()
if __name__=='__main__':
    run()
