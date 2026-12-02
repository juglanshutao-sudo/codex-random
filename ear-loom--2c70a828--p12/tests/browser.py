"""Exercise desktop, touch, file roundtrip, live sound graph and actual WAV download."""
import argparse
import array
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import sys
import tempfile
from threading import Thread
import wave
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


TAP = """(() => {
  const create = AudioContext.prototype.createBufferSource;
  window.live=[]; window.taps=[];
  AudioContext.prototype.createBufferSource=function(...args){
    const src=create.apply(this,args);
    const probe=this.createScriptProcessor(512,2,2);
    const silent=this.createGain(); silent.gain.value=0;
    src.connect(probe); probe.connect(silent); silent.connect(this.destination);
    window.taps.push([probe,silent]); window.live=[];
    probe.onaudioprocess=e=>{
      if (!src.buffer || !src.loop) return;
      const data=[0,1].map(ch=>Math.max(...e.inputBuffer.getChannelData(ch).map(Math.abs)));
      if(data.some(n=>n>0.001) && window.live.length<200) window.live.push(data);
    };
    return src;
  };
})();"""


def frequency(values):
    seq = values[200:5600]
    rises = [j-seq[j]/(seq[j+1]-seq[j]) for j in range(len(seq)-1) if seq[j] <= 0 < seq[j+1]]
    return (len(rises)-1)*24000/(rises[-1]-rises[0])


def run(save):
    server = ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}'
    evidence = {}
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
        desk=browser.new_context(viewport={'width':1280,'height':920},device_scale_factor=1)
        desk.add_init_script(TAP)
        p=desk.new_page()
        errors=[]
        p.on('pageerror',lambda err: errors.append(str(err)))
        p.goto(url);p.locator('#chart polyline').first.wait_for()
        if save:p.screenshot(path=ROOT/'evidence/desktop.png',full_page=True)
        p.locator('#play').click()
        p.wait_for_function('window.live.length>5')
        p.wait_for_timeout(2100)
        assert p.locator('#play').get_attribute('aria-pressed')=='true'
        evidence['live_stereo_peaks']=p.evaluate('live.slice(4,7)')
        assert all(all(v>.05 for v in pair) for pair in evidence['live_stereo_peaks'])
        p.get_by_role('button',name='左耳独奏').click()
        p.wait_for_function('window.live.length>5')
        evidence['live_left_peaks']=p.evaluate('live.slice(-3)')
        assert all(l>.05 and r==0 for l,r in evidence['live_left_peaks'])
        p.locator('#play').click()
        p.locator('#beatButtons button').nth(2).click()
        p.locator('#a').select_option('75');p.locator('#route').select_option('true')
        p.get_by_role('button',name='左右互换').click()
        p.locator('#leftNote').fill('测试标记：左耳第三拍');p.locator('#rightNote').fill('测试标记：右耳交错')
        with p.expect_download() as d:p.locator('#save').click()
        score_path=Path(tmp)/'score.json';d.value.save_as(score_path)
        with p.expect_download() as d:p.locator('#downloadWav').click()
        wav_path=Path(tmp)/'edited.wav';d.value.save_as(wav_path)
        with wave.open(str(wav_path),'rb') as f:
            assert f.getnchannels()==2 and f.getframerate()==24000
            f.setpos(12000);v=array.array('h',f.readframes(6000))
            if sys.byteorder!='little':v.byteswap()
        evidence['edited_swap_beat3_hz']=[round(frequency(v[::2]),3),round(frequency(v[1::2]),3)]
        assert all(abs(x-y)<.2 for x,y in zip(evidence['edited_swap_beat3_hz'],[622.254,440]))
        p.reload();assert p.locator('#leftNote').input_value()=='测试标记：左耳第三拍'
        p.get_by_role('button',name='双耳合听').click()
        assert not p.locator('#leftNote').input_value()
        p.locator('#recall').click()
        assert p.locator('#rightNote').input_value()=='测试标记：右耳交错'
        p.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
        p.wait_for_function("document.getElementById('status').textContent.includes('打开失败')")
        assert p.locator('#a').input_value()=='75'
        mob=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
        m=mob.new_page();m.goto(url);m.locator('#chart polyline').first.wait_for()
        m.locator('#beatButtons button').nth(5).tap();assert m.locator('#beatNo').inner_text()=='06'
        if save:m.screenshot(path=ROOT/'evidence/touch.png',full_page=True)
        assert m.evaluate('document.documentElement.scrollWidth===innerWidth')
        m.locator('#file').set_input_files(score_path)
        m.wait_for_function("document.getElementById('a').value==='75'")
        assert m.locator('#leftNote').input_value()=='测试标记：左耳第三拍'
        assert m.locator('#rightNote').input_value()=='测试标记：右耳交错'
        evidence.update(desktop=[1280,920],touch=[390,844],browser=browser.version,errors=errors,
                        json_roundtrip=True,restored_local=True,history_recalled=True,invalid_import_preserved=True)
        assert not errors
        browser.close()
    server.shutdown(); server.server_close()
    return evidence


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--screenshots',action='store_true')
    print(json.dumps(run(parser.parse_args().screenshots),indent=2))
