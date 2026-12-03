"""Exercise the normal browser controls, save downloads and capture the resulting interface."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys, shutil
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
path=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]) if len(sys.argv)>1 else path / 'evidence'
out.mkdir(parents=True,exist_ok=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(path)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1360,'height':938},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{server.server_port}/')
    page.screenshot(path=out/'desktop.png',full_page=True)
    def export(id,filename):
        with page.expect_download() as info:page.locator('#'+id).click()
        info.value.save_as(out/filename)
    export('pdf','three-bands.pdf');export('save','three-bands.json')
    # A pointer drag must move the physical centre by the displayed scale.
    hit=page.locator('[data-station="2"] rect').first.bounding_box()
    width=page.locator('#drawing svg').bounding_box()['width']
    x=hit['x']+hit['width']/2;y=hit['y']+hit['height']/2
    page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+width*684/800*10/210,y,steps=8);page.mouse.up()
    assert abs(float(page.locator('#center').input_value())-64)<.1
    page.locator('#file').set_input_files(out/'three-bands.json')
    page.locator('#preset').select_option('five')
    export('pdf','five.pdf')
    page.locator('#stations button').nth(1).click()
    page.locator('#center').fill('70');page.locator('#center').press('Tab')
    page.locator('#kind').select_option('band')
    assert '63 / 77' in page.locator('#position').inner_text()
    export('pdf','edited.pdf');export('save','edited.json')
    page.locator('#origin').select_option('tail')
    assert '133 / 147' in page.locator('#position').inner_text()
    page.locator('#origin').select_option('head')
    assert '63 / 77' in page.locator('#position').inner_text()
    page.locator('#center').fill('105');page.locator('#center').press('Tab')
    assert page.locator('#pdf').is_disabled() and '相交' in page.locator('#errors').inner_text()
    page.screenshot(path=out/'conflict.png',full_page=True)
    page.locator('#file').set_input_files(out/'edited.json')
    assert page.locator('#pdf').is_enabled()
    page.locator('#stations button').nth(1).click()
    assert '63 / 77' in page.locator('#position').inner_text()
    page.locator('#measured').fill('98.5')
    assert '98.5%' in page.locator('#diagnosis').inner_text()
    page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
    assert '无法打开' in page.locator('#notice').inner_text()
    page.locator('#length').fill('300');page.locator('#length').press('Tab')
    assert page.locator('#pdf').is_disabled() and '265' in page.locator('#errors').inner_text()
    page.locator('#file').set_input_files(out/'three-bands.json')
    page.set_viewport_size({'width':390,'height':844});page.screenshot(path=out/'mobile.png',full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth')<=390
    assert not errors,errors
    print('Real browser: presets, pointer drag, edit, double flip, conflict guard, paper overflow, JSON reopening, malformed input, calibration and mobile width passed.')
    browser.close()
