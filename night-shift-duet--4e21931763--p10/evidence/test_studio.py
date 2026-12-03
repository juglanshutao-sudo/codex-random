"""Run Chromium against an actual loopback server. Check every solo/mix export."""
import functools
import http.server
import json
import subprocess
import tempfile
import threading
import wave
from pathlib import Path

import numpy as np
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CUTS = {'all':(0,78.142),'window':(8.973,16.637),'reply':(30.937,38.489),'sign':(69.031,77.162)}
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def decode(file):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(file),'-c:a','pcm_s16le','-f','s16le','-'])
    return np.frombuffer(raw,'<i2')

def main():
    tracks={name:decode(ROOT/'recording'/f) for name,f in
            [('mix','night-shift.wav'),('A','desk-A.flac'),('B','desk-B.flac')]}
    checked=[]
    handler=functools.partial(Quiet,directory=str(ROOT))
    with http.server.ThreadingHTTPServer(('127.0.0.1',0),handler) as server, sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://127.0.0.1:{server.server_port}/'
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
        page=browser.new_page(viewport={'width':1280,'height':810},accept_downloads=True)
        errors=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        # A test-only meter taps the actual destination-bound gains.
        page.add_init_script('''(() => {
          const connect=AudioNode.prototype.connect;
          AudioNode.prototype.connect=function(to,...args){
            if(to instanceof AudioDestinationNode){
              const ctx=this.context;
              if(!window.testMeter){window.testMeter=ctx.createAnalyser();window.testMeter.fftSize=2048}
              connect.call(this,window.testMeter);
            }
            return connect.call(this,to,...args);
          };
        })()''')
        page.goto(url,wait_until='networkidle')
        page.wait_for_function("!document.querySelector('#play').disabled")
        page.screenshot(path=str(ROOT/'evidence/desktop.png'),full_page=True)
        page.click('[data-cut=reply]')
        page.click('#play')
        page.wait_for_function("document.querySelector('#play span').textContent==='暂停'")
        page.wait_for_function("Number(document.querySelector('#seek').value)>31.25")
        # Check that there is actual nonzero audio in the running destination branch.
        meter=page.evaluate('''() => {const a=new Float32Array(testMeter.fftSize);
          testMeter.getFloatTimeDomainData(a);return Math.max(...a.map(Math.abs))}''')
        assert meter>.001, meter
        before=float(page.locator('#seek').input_value())
        page.click('[data-voice=A]')
        after=float(page.locator('#seek').input_value())
        assert before<=after<before+.6 and page.locator('#play span').inner_text()=='暂停'
        page.click('#play')
        paused=page.locator('#seek').input_value()
        page.wait_for_timeout(170)
        assert page.locator('#seek').input_value()==paused
        def seek(t):
            page.locator('#seek').evaluate("(s,t)=>{s.value=t;s.dispatchEvent(new Event('input'))}",t)
        seek(32.0)
        page.locator('#seek').press('ArrowRight')
        assert float(page.locator('#seek').input_value())==33.0
        seek(38.27)
        page.check('#loop')
        page.click('#play')
        page.wait_for_function("Number(document.querySelector('#seek').value)<31.7")
        page.uncheck('#loop')
        seek(38.36)
        page.wait_for_function("document.querySelector('#play span').textContent==='播放'")
        assert abs(float(page.locator('#seek').input_value())-38.489)<.0011
        for cut,(start,end) in CUTS.items():
            page.click(f'[data-cut={cut}]')
            for hand,samples in tracks.items():
                page.click(f'[data-voice={hand}]')
                with page.expect_download() as task: page.click('#save')
                path=Path(tmp)/task.value.suggested_filename
                task.value.save_as(path)
                with wave.open(str(path)) as w:
                    assert (w.getsampwidth(),w.getnchannels(),w.getframerate())==(2,1,24000)
                    got=np.frombuffer(w.readframes(w.getnframes()),'<i2')
                target=samples[round(start*24000):round(end*24000)]
                assert np.array_equal(got,target),(cut,hand,len(got),len(target),max(abs(got-target)))
                checked.append(dict(cut=cut,voice=hand,samples=len(got),bit_exact=True))
        page.set_viewport_size({'width':390,'height':844})
        page.click('[data-cut=sign]');page.click('[data-voice=B]')
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        page.screenshot(path=str(ROOT/'evidence/mobile.png'),full_page=True)
        page.reload(wait_until='networkidle')
        page.route('**/desk-A.flac',lambda route:route.abort())
        page.click('#play')
        page.wait_for_function("document.querySelector('#notice').textContent.includes('音频未载入')")
        page.unroute('**/desk-A.flac')
        page.click('#play')
        page.wait_for_function("document.querySelector('#play span').textContent==='暂停'")
        page.click('#play')
        assert not errors,errors
        print(json.dumps(dict(browser=browser.version,destination_peak=meter,cut='reply',
                              position_before_switch=before,position_after_switch=after,
                              pause_position=paused,loop_boundary_passed=True,ended_correctly=True,keyboard_seek_s=1,
                              download_roundtrips=checked,touch_layout_overflow=False,
                              asset_error_recovered=True,page_errors=errors),indent=2))
        browser.close();server.shutdown()
if __name__=='__main__': main()
