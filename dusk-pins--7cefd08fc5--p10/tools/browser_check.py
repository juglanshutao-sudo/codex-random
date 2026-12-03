"""Exercise the UI with Chromium. Pass a directory to keep screenshots and downloads."""
import argparse
import functools
import json
import shutil
import subprocess
import threading
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def capture(page):
    return page.locator('#plate').evaluate("(c)=>c.toDataURL()")

def download(page,button,path):
    with page.expect_download() as event: page.locator(button).click()
    event.value.save_as(path)

def main(out):
    out.mkdir(parents=True,exist_ok=True)
    with ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT)) as server,sync_playwright() as p:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        url=f'http://127.0.0.1:{server.server_port}/'
        page=browser.new_page(viewport={'width':1280,'height':900},accept_downloads=True)
        errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(url);page.wait_for_function("document.querySelector('#status').textContent.startsWith('Scene open')")
        page.screenshot(path=out/'desktop-opening.png',full_page=True)
        original=json.loads((ROOT/'examples/the-last-window.json').read_text())
        sheet=out/'original-contact.png'
        download(page,'#sheet',sheet)
        # Compare every contact cell to an independent Node rendering of the live frame number.
        raw=subprocess.check_output(['node',str(ROOT/'tools/film.cjs')])
        cine=Image.open(sheet).convert('RGB')
        assert cine.size==(576,260)
        for i,f in enumerate([0,23,48,71,96,119]):
            x=i%3*192;y=i//3*130
            cell=cine.crop((x,y,x+192,y+108))
            assert cell.tobytes()==raw[f*192*108*3:(f+1)*192*108*3]
        page.locator('#play').click();page.wait_for_function("Number(document.querySelector('#scrub').value)>2")
        page.locator('#play').click();frozen=page.locator('#scrub').input_value();page.wait_for_timeout(130)
        assert page.locator('#scrub').input_value()==frozen
        page.locator('#shots button').nth(1).click();assert page.locator('#scrub').input_value()=='48'
        page.locator('#next').click();before=capture(page)
        page.locator('#lamp').focus();page.locator('#lamp').press('End')
        relit=capture(page);assert before!=relit
        page.locator('#height').click();height=capture(page);assert height!=relit
        page.locator('[data-tool=rake]').click()
        plate=page.locator('#plate');box=plate.bounding_box();x=box['x']+box['width']*.54;y=box['y']+box['height']*.43
        page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+25,y+5,steps=7);page.mouse.up()
        plate.focus();plate.press('ArrowRight');plate.press('Enter');assert capture(page)!=height
        page.locator('#exposure').click();page.screenshot(path=out/'desktop-edit.png',full_page=True)
        edited=out/'edited-scene.json';download(page,'#save',edited)
        data=json.loads(edited.read_text());assert len(data['relief'])==len(original['relief'])+1
        assert len(data['lights'])==len(original['lights'])+1
        shots=[]
        for name in range(3):
            page.locator('#shots button').nth(name).click();page.locator('#next').click();shots.append(capture(page))
        page.locator('#file').set_input_files(edited);page.wait_for_function("document.querySelector('#status').textContent.startsWith('Scene open')")
        reopened=[]
        for name in range(3):
            page.locator('#shots button').nth(name).click();page.locator('#next').click();reopened.append(capture(page))
        assert reopened==shots
        page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
        page.wait_for_function("document.querySelector('#status').textContent.startsWith('Open failed')")
        assert capture(page)==shots[-1]
        mobile=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,reduced_motion='reduce')
        mobile.goto(url);mobile.wait_for_function("document.querySelector('#status').textContent.startsWith('Scene open')")
        mobile.locator('#shots button').nth(2).tap();mobile.locator('#plate').tap(position={'x':120,'y':80})
        mobile.screenshot(path=out/'mobile-edit.png',full_page=True)
        assert mobile.evaluate("document.documentElement.scrollWidth===innerWidth")
        assert not errors
        browser.close();server.shutdown()
    result=dict(contact_cells_matched=6,contact_frames_zero_based=[0,23,48,71,96,119],play_pause=True,
        relief_inserted=1,lamp_inserted=1,edited_reopen_frames_matched=3,malformed_preserved=True,desktop=[1280,900],mobile=[390,844],touch_edit=True,local_http=True,page_errors=errors)
    (out/'v1-browser.json').write_text(json.dumps(result,indent=2)+'\n');print(result)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('out',type=Path);main(parser.parse_args().out)
