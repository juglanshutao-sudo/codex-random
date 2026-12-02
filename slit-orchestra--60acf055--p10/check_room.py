"""Exercise the actual listening-room UI and export buttons; optional Playwright QA."""
import argparse
import json
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import wave
import numpy as np
from playwright.sync_api import sync_playwright
from src.reader import scan
from src.score import NAMES
from session_render import render

ROOT=Path(__file__).resolve().parent

def run(out):
    out.mkdir(parents=True,exist_ok=True)
    edition = (ROOT/'release'/'listen.html').read_text()
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        chromium=os.environ.get('CHROMIUM') or shutil.which('chromium')
        browser=pw.chromium.launch(executable_path=chromium, args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1280,'height':820},device_scale_factor=1)
        errors=[]
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.set_content(edition)
        page.wait_for_function("document.querySelector('#apply').disabled === false")
        page.screenshot(path=str(out/'room-desktop.png'),full_page=True)
        page.locator('#play').click()
        page.wait_for_function("document.querySelector('audio').currentTime > .3")
        page.locator('#play').click()
        assert page.locator('audio').evaluate('(a)=>a.paused')
        print('Transport: play advanced >0.3 s, then pause confirmed.')
        for n in (1,2,0):
            page.locator('.act').nth(n).click()
            assert page.locator('audio').evaluate('(a)=>a.currentTime')==12*n
        print('Movement buttons: 12 → 24 → 0 s confirmed.')
        page.set_viewport_size({'width':390,'height':844})
        page.screenshot(path=str(out/'room-mobile.png'),full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.set_viewport_size({'width':1280,'height':820})
        page.locator('#bench summary').click()
        page.locator('#seek').evaluate("(e)=>{e.value=1.2;e.dispatchEvent(new Event('input'))}")
        page.select_option('#operation','comb')
        page.locator('#apply').click()
        page.wait_for_function("document.querySelector('audio').readyState>=2 && document.querySelector('audio').currentTime>1")
        print(page.locator('#notice').inner_text())
        def save(button, suffix=''):
            with page.expect_download() as event: page.locator('#'+button).click()
            download=event.value
            path=Path(tmp)/(suffix+download.suggested_filename)
            download.save_as(path)
            return path

        def use_cut(time, tool, length):
            page.locator('#seek').evaluate("(e,t)=>{e.value=t;e.dispatchEvent(new Event('input'))}",time)
            page.select_option('#operation',tool)
            page.select_option('#length',str(length))
            page.locator('#apply').click()
            page.wait_for_function("t=>document.querySelector('audio').readyState>=2 && Math.abs(document.querySelector('audio').currentTime-t)<.001",arg=time)

        # Erase part of the just-drawn teeth. Reversing these cuts changes the result.
        use_cut(1.40,'mute',2000)
        use_cut(16.695,'widen',1000)
        use_cut(35.800,'comb',8000)
        session=save('sessionSave')
        recipe=json.loads(session.read_text())
        assert len(recipe['cuts'])==4 and recipe['cuts'][-1]['to']==96000
        assert recipe['cursor']==286400
        expected=save('savewav','before-')
        print('Four cuts saved, including overlapping comb/erase and final movement clipping at 36.000 s.')
        page.select_option('#cue','0')
        for button,variant in [('listenA','MASTER'),('listenB','EDIT')]:
            page.locator('#'+button).click()
            page.wait_for_function("()=>!document.querySelector('audio').paused && document.querySelector('audio').currentTime>=1.1")
            assert variant in page.locator('#reel').inner_text()
            current=page.locator('audio').evaluate('(a)=>a.currentSrc.slice(0,5)')
            assert current==('data:' if button=='listenA' else 'blob:')
            page.wait_for_function("()=>document.querySelector('audio').paused && Math.abs(document.querySelector('audio').currentTime-1.9)<.002")
            print(variant,'A/B audition played 1.100–1.900 s, automatically paused on the same endpoint.')
        bad=dict(recipe,cuts=recipe['cuts']+[{'movement':9,'tool':'comb','from':12,'to':15}])
        page.locator('#sessionOpen').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':json.dumps(bad).encode()})
        page.wait_for_function("()=>document.querySelector('#notice').textContent.includes('Invalid cut 5')")
        assert save('savewav','after-failure-').read_bytes()==expected.read_bytes()
        print('Invalid fifth cut: existing edited WAV preserved byte for byte.')
        page.locator('#undo').click()
        page.wait_for_function("document.querySelector('audio').currentSrc.startsWith('data:audio/wav;')")
        print('Restore master: original source re-opened.')

        # Discard the entire browser page and import the JSON into a new instance.
        page.close();page=browser.new_page(viewport={'width':1280,'height':820},device_scale_factor=1)
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.set_content(edition)
        page.locator('#bench summary').click()
        page.wait_for_function("document.querySelector('#sessionOpen').disabled === false")
        page.locator('#sessionOpen').set_input_files(session)
        page.wait_for_function("()=>document.querySelector('#notice').textContent.startsWith('Opened 4 cuts') && Math.abs(document.querySelector('audio').currentTime-35.8)<.001")
        assert save('savewav','reopened-').read_bytes()==expected.read_bytes()
        print('Fresh page restored ordered cuts, 35.800 s playhead and byte-identical WAV.')
        check_dir=Path(tmp)/'python-edition'
        render(session,ROOT/'release'/'plates',check_dir)
        paths=[]
        for i in range(3):
            page.locator('.act').nth(i).click()
            paths.append(save('saveplate'))
        from PIL import Image
        for p,n in zip(paths,NAMES):
            a=np.array(Image.open(p).convert('L'))
            b=np.array(Image.open(check_dir/'plates'/(n+'.png')).convert('L'))
            assert np.array_equal(a,b)
        with wave.open(str(expected)) as w:
            pcm=np.frombuffer(w.readframes(w.getnframes()),'<i2')
        rescanned=scan(paths)
        peak=int(np.max(abs(rescanned.astype(int)-pcm.astype(int))))
        assert peak<=1
        print(f'All 3 re-imported PNGs match Python session replay pixel for pixel. Python rescan vs browser WAV max difference {peak} across {len(pcm)} samples.')
        print('Reopened WAV SHA-256:',hashlib.sha256(expected.read_bytes()).hexdigest())
        page.select_option('#cue','1')
        page.locator('#seek').evaluate("(e)=>{e.value=1.384;e.dispatchEvent(new Event('input'))}")
        page.screenshot(path=str(out/'room-edit.png'),full_page=True)
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=str(out/'room-session-mobile.png'),full_page=True)
        assert not errors,errors
        print('Page errors: none. Mobile width: 390 CSS px, no horizontal overflow.')
        browser.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    run(p.parse_args().output)
