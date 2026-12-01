"""Run from the project directory. CHROMIUM selects a system browser."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import hashlib
import json
import os
import struct

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evidence'
EXAMPLES = ROOT / 'examples'

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

@contextmanager
def server():
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=ROOT)) as host:
        thread=Thread(target=host.serve_forever, daemon=True)
        thread.start()
        try:
            yield 'http://127.0.0.1:'+str(host.server_port)
        finally:
            host.shutdown()
            thread.join()

def pull(page, button, destination):
    with page.expect_download() as dl:
        page.locator(button).click()
    dl.value.save_as(destination)

def same_plate(page):
    raw=page.locator('#paper').evaluate('(canvas)=>canvas.toDataURL()')
    return hashlib.sha256(raw.encode()).hexdigest()

def run():
    evidence={}
    with server() as url, sync_playwright() as pw, TemporaryDirectory() as temp:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        desktop=browser.new_context(viewport={'width':1440,'height':1000}, device_scale_factor=1)
        page=desktop.new_page()
        errors=[]
        page.on('pageerror', lambda e:errors.append(str(e)))
        page.goto(url)
        page.locator('#beats button').first.wait_for()
        page.evaluate('document.fonts.ready')
        page.screenshot(path=EVIDENCE/'desktop.png',full_page=True)
        pull(page,'#save',EXAMPLES/'tide-letter.score.json')
        pull(page,'#png',EXAMPLES/'tide-letter.png')
        png=(EXAMPLES/'tide-letter.png').read_bytes()
        assert png[:8]==b'\x89PNG\r\n\x1a\n'
        assert struct.unpack('>II',png[16:24])==(3000,2100)
        assert page.locator('#status').inner_text().startswith('完整图版')
        initial=same_plate(page)
        page.select_option('#presets','1')
        assert initial!=same_plate(page)
        page.locator('#title').fill('寄向西港')
        page.locator('#title').press('Enter')
        page.locator('#advanced summary').click()
        page.locator('#dx').focus()
        page.keyboard.press('ArrowRight')
        page.locator('#beats button').nth(2).click()
        page.get_by_role('button',name='三色').click()
        page.locator('#offset').focus()
        page.keyboard.press('ArrowRight')
        final=same_plate(page)
        page.locator('#play').click()
        page.wait_for_function("Number(document.querySelector('#time').value)>1 && Number(document.querySelector('#time').value)<50")
        page.locator('#play').click()
        paused=page.locator('#time').input_value()
        page.wait_for_timeout(170)
        assert paused==page.locator('#time').input_value()
        page.locator('#play').click()
        page.wait_for_function("v=>Number(document.querySelector('#time').value)>v",arg=float(paused))
        page.locator('#time').focus()
        page.keyboard.press('Home')
        assert page.locator('#time').input_value()=='0'
        page.keyboard.press('End')
        assert same_plate(page)==final
        page.locator('#time').evaluate('''el=>{el.value=13;el.dispatchEvent(new Event('input'))}''')
        assert '抬笔经过' in page.locator('#transport-state').inner_text()
        page.screenshot(path=EVIDENCE/'pen-up.png',full_page=True)
        # Replay from 71.2 s to the exact final canvas using real animation frames.
        page.locator('#time').evaluate('''el=>{el.value=71.2;el.dispatchEvent(new Event('input'))}''')
        page.locator('#play').click()
        page.wait_for_function("document.querySelector('#time').value==='72'")
        assert same_plate(page)==final
        edited=Path(temp)/'edited.json'
        pull(page,'#save',edited)
        content=json.loads(edited.read_text())
        assert (content['title'],content['dx'],content['plates'],content['offset'],content['gate'][2])==('寄向西港',.012,3,49,0)
        page.reload()
        assert same_plate(page)==final
        page.select_option('#presets','2')
        page.locator('#file').set_input_files(edited)
        page.wait_for_function("document.querySelector('#status').textContent.includes('已打开')")
        assert same_plate(page)==final
        page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
        page.wait_for_function("document.querySelector('#status').textContent.includes('打开失败')")
        assert same_plate(page)==final
        evidence['desktop']={'viewport':[1440,1000],'png_bytes':len(png),'png_dimensions':[3000,2100],
            'default_canvas_sha256':initial,'edited_canvas_sha256':final,'sample_changed':True,
            'pause_and_resume':True,'pen_up_at_13s':True,'replay_endpoint_identical':True,'scrub_home_end':True,'refresh_and_file_reopen_identical':True,
            'invalid_file_preserved_score':True,'errors':errors}
        mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,
                                    device_scale_factor=1,reduced_motion='reduce')
        phone=mobile.new_page()
        phone.goto(url)
        phone.locator('#beats button').first.wait_for()
        phone.evaluate('document.fonts.ready')
        phone.screenshot(path=EVIDENCE/'mobile.png',full_page=True)
        assert phone.evaluate('document.documentElement.scrollWidth===innerWidth')
        phone.get_by_role('button',name='单色').tap()
        assert phone.locator('#offset').is_disabled()
        phone.locator('#beats button').first.tap()
        assert phone.locator('#beats button').first.get_attribute('aria-pressed')=='false'
        mobile_score=Path(temp)/'mobile.json'
        pull(phone,'#save',mobile_score)
        phone.reload()
        phone.locator('#file').set_input_files(mobile_score)
        phone.wait_for_function("document.querySelector('#status').textContent.includes('已打开')")
        assert phone.locator('#offset').is_disabled()
        mobile_png=Path(temp)/'mobile.png'
        pull(phone,'#png',mobile_png)
        assert struct.unpack('>II',mobile_png.read_bytes()[16:24])==(3000,2100)
        assert not errors
        evidence['mobile']={'viewport':[390,844],'touch':True,'reduced_motion':True,
            'horizontal_overflow':False,'touch_gate_and_single_plate':True,'file_reopen_and_export':True}
        evidence['chromium']=browser.version
        browser.close()
    (EVIDENCE/'browser.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print(json.dumps(evidence,indent=2))

if __name__=='__main__':
    run()
