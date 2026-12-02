"""Exercise the actual listening-room UI and export buttons; optional Playwright QA."""
import argparse
import os
from pathlib import Path
import shutil
import tempfile
import wave
import numpy as np
from playwright.sync_api import sync_playwright
from src.reader import scan
from src.score import NAMES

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
        page.screenshot(path=str(out/'room-edit.png'),full_page=True)
        outputs=[]
        for button in ('saveplate','savewav'):
            with page.expect_download() as event: page.locator('#'+button).click()
            download=event.value
            path=Path(tmp)/download.suggested_filename
            download.save_as(path);outputs.append(path)
        with wave.open(str(outputs[1])) as w: browser_pcm=np.frombuffer(w.readframes(w.getnframes()),'<i2')
        paths=[outputs[0]]+[ROOT/'release'/'plates'/(n+'.png') for n in NAMES[1:]]
        rescanned=scan(paths)
        peak=int(np.max(abs(rescanned.astype(int)-browser_pcm.astype(int))))
        assert peak<=1
        print(f'Browser-edited PNG rescanned by Python vs browser WAV: max difference {peak} PCM counts / {len(rescanned)} samples.')
        page.locator('#undo').click()
        page.wait_for_function("document.querySelector('audio').currentSrc.startsWith('data:audio/wav;')")
        print('Restore master: original source re-opened.')
        assert not errors,errors
        print('Page errors: none. Mobile width: 390 CSS px, no horizontal overflow.')
        browser.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    run(p.parse_args().output)
