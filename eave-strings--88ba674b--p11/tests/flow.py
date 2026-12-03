"""Exercise the public UI and decode its actual downloaded files. Optional --out saves evidence."""
import argparse
import hashlib
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import pathlib
import tempfile
import wave

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
TAP = """
const original = AudioNode.prototype.connect;
AudioNode.prototype.connect = function(destination,...args){
  if(destination instanceof AudioDestinationNode){
    window.meter = this.context.createAnalyser();
    original.call(this,window.meter);
    window.outContext=this.context;
  }
  return original.call(this,destination,...args);
};
window.readMeter=()=>{
  if(!window.meter)return 0;
  const a=new Float32Array(meter.fftSize);meter.getFloatTimeDomainData(a);
  return Math.sqrt(a.reduce((s,x)=>s+x*x,0)/a.length);
};
"""


def result_wav(path):
    with wave.open(str(path)) as f:
        n, rate = f.getnframes(), f.getframerate()
        assert (n, rate, f.getnchannels(), f.getsampwidth()) == (456000, 24000, 2, 2)
        pcm = np.frombuffer(f.readframes(n), '<i2').reshape(-1, 2).astype(float) / 32768
    peak = float(np.max(np.abs(pcm)))
    assert .02 < peak < .99 and np.max(np.abs(pcm[-1])) == 0
    def rms(a):
        return float(np.sqrt(np.mean(a * a)))
    tail = [rms(pcm[16*rate:16*rate+rate//4]), rms(pcm[-rate//4:])]
    assert 0 < tail[1] < tail[0]
    return dict(rate=rate, frames=n, peak=peak, rms=float(rms(pcm)),
                first_last_quarter_second_of_release=tail,
                left_right_rms=[rms(pcm[:, i]) for i in range(2)],
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def run(out, url):
    out.mkdir(parents=True, exist_ok=True)
    samples=out/'samples'; samples.mkdir(exist_ok=True)
    def save(page, selector, path):
        with page.expect_download() as download:
            page.locator(selector).click()
        download.value.save_as(path)
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',ignore_default_args=['--mute-audio'],args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
        page=browser.new_page(viewport={'width':1360,'height':910},device_scale_factor=1)
        page.on('pageerror', lambda err:errors.append(str(err)))
        page.add_init_script(TAP)
        page.goto(url)
        page.locator('#wav:enabled').wait_for()
        save(page,'#wav',samples/'through-draft.wav')
        wav_info=result_wav(samples/'through-draft.wav')
        save(page,'#png',samples/'through-draft.png')
        with Image.open(samples/'through-draft.png') as im:
            im.load(); assert im.size==(1400,850) and all(b-a>100 for a,b in im.convert('RGB').getextrema())
        page.locator('#files').click()
        save(page,'#save',samples/'through-draft.json')
        page.locator('button[aria-label="关闭"]').click()
        page.locator('#play').click()
        page.wait_for_function('readMeter()>.003')
        rms=page.evaluate('readMeter()')
        assert page.evaluate('outContext.state')=='running'
        page.locator('#play').click()
        pause=page.locator('#clock').inner_text()
        page.wait_for_timeout(160)
        assert pause==page.locator('#clock').inner_text()
        page.locator('#play').click()
        page.wait_for_function('readMeter()>.003')
        # Draw during playback. A held pointer modifies visible points; release crossfades the new render.
        box=page.locator('#draw').bounding_box()
        x,y=box['x'],box['y'];w,h=box['width'],box['height']
        page.mouse.move(x+w*.37,y+h*.65);page.mouse.down();page.mouse.move(x+w*.51,y+h*.18,steps=9);page.mouse.up()
        page.locator('#wav:enabled').wait_for()
        assert '暂停' in page.locator('#play').inner_text()
        page.wait_for_function('readMeter()>.003')
        page.locator('#play').click()
        save(page,'#wav',out/'edited.wav')
        edited=result_wav(out/'edited.wav')
        assert edited['sha256']!=wav_info['sha256']
        page.locator('#undo').click();page.locator('#wav:enabled').wait_for()
        save(page,'#wav',out/'undone.wav')
        assert result_wav(out/'undone.wav')['sha256']==wav_info['sha256']
        page.locator('[data-mode="angle"]').click()
        pad=page.locator('#draw');pad.focus();pad.press('ArrowRight');pad.press('ArrowUp')
        page.locator('#wav:enabled').wait_for()
        page.locator('[data-mode="erase"]').click();pad.focus();pad.press('Delete')
        page.locator('#angle1').fill('120');page.locator('#angle1').press('Tab')
        page.locator('#note1').select_option('61');page.locator('#seed').fill('8001');page.locator('#seed').press('Tab')
        page.locator('#files').click();page.locator('#title').fill('过竹');page.locator('#title').press('Tab')
        save(page,'#save',out/'edited.json')
        edited_score=json.loads((out/'edited.json').read_text())
        assert edited_score['strings'][1]=={'angle':120,'note':61} and edited_score['title']=='过竹' and edited_score['seed']==8001
        page.locator('#import').set_input_files(dict(name='bad.json',mimeType='application/json',buffer=b'{}'))
        page.wait_for_function('document.querySelector("#file-status").textContent.includes("原谱已保留")')
        page.locator('#import').set_input_files(samples/'through-draft.json')
        page.wait_for_function('!document.querySelector("#file-dialog").open')
        page.locator('#wav:enabled').wait_for()
        save(page,'#wav',out/'reopened.wav')
        assert result_wav(out/'reopened.wav')['sha256']==wav_info['sha256']
        page.locator('[data-mode="power"]').click();page.locator('#rewind').click()
        page.locator('#play').click();page.locator('#seek').fill('5.8');page.wait_for_timeout(180)
        page.locator('#play').click()
        page.locator('h1').click()
        page.screenshot(path=out/'desktop.png',full_page=True)
        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce',device_scale_factor=1)
        mobile.on('pageerror',lambda err:errors.append(str(err)));mobile.goto(url)
        mobile.locator('#wav:enabled').wait_for();mobile.locator('[data-mode="angle"]').tap()
        m=mobile.locator('#draw').bounding_box()
        mobile.touchscreen.tap(m['x']+m['width']*.55,m['y']+m['height']*.3)
        mobile.locator('#wav:enabled').wait_for()
        assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
        mobile.screenshot(path=out/'mobile.png',full_page=True)
        mobile.locator('#files').tap();mobile.locator('#import').set_input_files(out/'edited.json')
        mobile.wait_for_function('document.querySelector("h1").textContent==="过竹"')
        assert not errors,errors
        browser.close()
    return dict(public_entry='index.html on loopback HTTP',sample=wav_info,edited=edited,context='running',destination_analyser_rms=rms,
                pause= pause,seed_and_tuning_roundtrip=True,reference_wav_restored_after_undo=True,
                byte_identical_after_reopen=True,mobile_touch_input=True,mobile_scroll_width=390,
                decoded_png=[1400,850],browser_errors=errors)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=pathlib.Path);args=parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        with ThreadingHTTPServer(('127.0.0.1',0), partial(SimpleHTTPRequestHandler,directory=ROOT)) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            print(json.dumps(run(args.out or pathlib.Path(temp),f'http://127.0.0.1:{server.server_port}/'),indent=2,ensure_ascii=False))
            server.shutdown()
