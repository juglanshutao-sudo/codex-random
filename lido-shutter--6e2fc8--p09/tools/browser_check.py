"""Operate the delivered local files with a real Chromium. Optionally supply an HTTP URL."""
import os
import shutil
import functools
import http.server
import threading
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(QuietHandler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
URL=sys.argv[1] if len(sys.argv)>1 else f'http://127.0.0.1:{server.server_port}/' 
OUT=Path(os.environ.get('LIDO_SCREENSHOTS',str(ROOT/'evidence')))
OUT.mkdir(parents=True, exist_ok=True)

def wait(page,state):
    page.wait_for_function("v => document.getElementById('art').dataset.rendered === v",arg=state)

with sync_playwright() as pw:
    chrome=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    page=chrome.new_page(viewport={'width':1380,'height':1000},device_scale_factor=1)
    faults=[];page.on('pageerror',lambda err:faults.append(str(err)))
    page.goto(URL);wait(page,'0-0-proof')
    page.screenshot(path=OUT/'desktop.png',full_page=True)
    page.locator('#stage').focus();page.keyboard.press('ArrowRight');wait(page,'0-1-proof')
    page.locator('#scenes button').nth(1).click();wait(page,'1-0-proof')
    page.locator('#stage').focus();page.keyboard.press('End');wait(page,'1-3-proof')
    page.screenshot(path=OUT/'lane.png',full_page=True)
    page.locator('#scenes button').nth(2).click();wait(page,'2-0-proof')
    page.locator('#mode').select_option('mask');wait(page,'2-0-mask')
    box=page.locator('#stage').bounding_box()
    x,y=box['x']+box['width']*.25,box['y']+box['height']*.5
    page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+box['width']/10,y,steps=3);page.mouse.up()
    wait(page,'2-1-mask');page.screenshot(path=OUT/'shutter.png',full_page=True)
    page.locator('#mode').select_option('base');wait(page,'2-1-base')
    assert page.locator('#phase').is_disabled()
    page.locator('#scenes button').first.click();page.locator('#mode').select_option('proof');wait(page,'0-1-proof')
    page.locator('#scenes button').nth(1).click();wait(page,'1-3-proof')
    page.locator('#scenes button').nth(2).click();wait(page,'2-1-proof')
    page.screenshot(path=OUT/'buoy.png',full_page=True)
    page.locator('#mode').select_option('reading');wait(page,'2-1-reading')
    page.screenshot(path=OUT/'reconstruction.png',full_page=True)
    # Compare the *displayed* black-bar composite with the independently
    # addressed original frame strip for all 12 scene/position combinations.
    for scene,slug in enumerate(('dive','lane','buoy')):
        page.locator('#scenes button').nth(scene).click()
        page.locator('#mode').select_option('mask')
        page.locator('#stage').focus();page.keyboard.press('Home')
        for pos in range(4):
            wait(page,f'{scene}-{pos}-mask')
            error=page.evaluate("""async ([slug,pos])=>{
              const proof=new Image();proof.src='media/'+slug+'-proof.png';await proof.decode();
              const canvas=document.createElement('canvas');canvas.width=960;canvas.height=520;
              const reference=canvas.getContext('2d');reference.drawImage(proof,0,-520*pos);
              const original=reference.getImageData(0,0,960,520).data;
              const visible=document.querySelector('#art').getContext('2d').getImageData(0,0,960,520).data;
              for(let i=0;i<visible.length;i+=4){
                const open=Math.floor((i/4%960)/4)%4===pos;
                for(let k=0;k<3;k++)if(visible[i+k]!== (open?original[i+k]:0))return i/4;
              }return -1;
            }""",[slug,pos])
            assert error==-1,(slug,pos,error)
            if pos<3: page.keyboard.press('ArrowRight')
    page.locator('.diagnosis summary').click()
    assert page.locator('.diagnosis dd').last.is_visible()
    with page.expect_download() as info: page.locator('.pdf').click()
    assert info.value.suggested_filename=='after-the-lido.pdf' and not info.value.failure()
    assert info.value.path().read_bytes()==(ROOT/'print/after-the-lido.pdf').read_bytes()
    mobile=chrome.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mp=mobile.new_page();mp.goto(URL);wait(mp,'0-0-proof')
    assert mp.evaluate("document.documentElement.scrollWidth===innerWidth")
    mp.screenshot(path=OUT/'mobile.png',full_page=True)
    mp.locator('#mode').select_option('mask');wait(mp,'0-0-mask')
    mp.screenshot(path=OUT/'mobile-mask.png',full_page=True)
    mp.locator('#mode').select_option('proof');wait(mp,'0-0-proof')
    mp.locator('#scenes button').nth(2).tap();wait(mp,'2-0-proof')
    mp.locator('#next').tap();wait(mp,'2-1-proof')
    assert not faults, faults
    print('Chromium',chrome.version,'desktop/mobile: 3 scenes, independent positions, keyboard, drag, touch buttons, 4 modes, PDF download and width PASS; every canvas pixel in all 12 physical-mask views matches original or black')
    chrome.close()
