"""Use the private listening entry, reveal the score, verify its exports and orientation cue."""
import argparse
import array
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import shutil
import sys
import tempfile
from threading import Thread
import wave
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass


def raw(path):
    with wave.open(str(path),'rb') as f:
        assert f.getparams()[:4]==(2,2,24000,48000)
        data=array.array('h',f.readframes(48000))
        if sys.byteorder!='little':data.byteswap()
        return data[::2],data[1::2]


def hz(values):
    if not any(values):return None
    x=[i-values[i]/(values[i+1]-values[i]) for i in range(150,5800) if values[i]<=0<values[i+1]]
    return round(24000*(len(x)-1)/(x[-1]-x[0]),4)


def measure(path,mode):
    data=raw(path)
    expected=[[60,71,69,67,67,64,64,60],[72,62,69,65,65,69,64,72]]
    if mode=='swap':expected.reverse()
    table=[]
    for i in range(8):
        row=[]
        for channel,samples in enumerate(data):
            value=hz(samples[i*6000:(i+1)*6000])
            if (channel,mode) in [(0,'right'),(1,'left')]:
                assert value is None
            else:
                target=440*2**((expected[channel][i]-69)/12)
                assert value is not None and abs(value-target)<.2
            row.append(value)
        table.append(row)
    return table


def run(capture,write_demo):
    result={}
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT))) as server, tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        base=f'http://127.0.0.1:{server.server_port}/'
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        result['chromium']=browser.version
        desk=browser.new_page(viewport={'width':1280,'height':920})
        desk.goto(base+'?listen=1')
        for id in ['#scoreData','#editControls','.legend']:
            assert desk.locator(id).is_hidden()
        desk.locator('#file').set_input_files(ROOT/'demo/meeting-points.json')
        desk.wait_for_function("document.getElementById('beatNo').textContent==='03'")
        desk.locator('#play').click()
        desk.wait_for_function("document.getElementById('play').getAttribute('aria-pressed')==='true'")
        desk.locator('#leftNote').fill('复核标记L');desk.locator('#rightNote').fill('复核标记R')
        desk.locator('#toggleScore').click()
        assert desk.locator('#chart circle[stroke]').count()==2
        assert desk.locator('#leftNote').input_value()=='复核标记L'
        assert desk.locator('#play').get_attribute('aria-pressed')=='true'
        desk.locator('#leftNote').fill('');desk.locator('#rightNote').fill('')
        desk.locator('#play').click()
        if capture:desk.screenshot(path=capture/'revealed-desktop.png',full_page=True)
        result['meeting_points_hz']={}
        for mode in ['stereo','swap','left','right']:
            desk.locator(f'[data-mode="{mode}"]').click()
            with desk.expect_download() as download:desk.locator('#downloadWav').click()
            file=Path(temp)/(mode+'.wav');download.value.save_as(file)
            result['meeting_points_hz'][mode]=measure(file,mode)
            if mode=='stereo':
                output=ROOT/'demo/meeting-points.wav'
                if write_demo:shutil.copyfile(file,output)
                else:assert output.read_bytes()==file.read_bytes()
        desk.locator('#play').click()
        desk.locator('#checkPanel summary').click()
        desk.locator('#checkAudio').evaluate('(a)=>a.play()')
        desk.wait_for_function("!document.getElementById('checkAudio').paused && document.getElementById('checkAudio').currentTime>0.12")
        assert desk.locator('#play').get_attribute('aria-pressed')=='false'
        desk.locator('#play').click()
        assert desk.locator('#checkAudio').evaluate('a=>a.paused')
        desk.locator('#play').click()
        desk.locator('#checkPanel summary').click()
        result['cue_duration_s']=desk.locator('#checkAudio').evaluate('a=>a.duration')
        assert result['cue_duration_s']==2
        peaks=[]
        for a,b in [(0,18000),(18000,24000),(24000,42000),(42000,48000)]:
            peaks.append([max(map(abs,ch[a:b])) for ch in raw(ROOT/'demo/headphone-check.wav')])
        assert peaks==[[6500,0],[0,0],[0,6500],[0,0]]
        result['cue_segment_peaks']=peaks
        touch=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        touch.goto(base+'?listen=1')
        assert touch.get_by_role('img').count()==0
        touch.locator('#file').set_input_files(ROOT/'demo/meeting-points.json')
        touch.wait_for_function("document.getElementById('beatNo').textContent==='03'")
        touch.locator('#play').tap()
        touch.get_by_role('button',name='停止试听').wait_for()
        if capture:touch.screenshot(path=capture/'listen-touch.png',full_page=True)
        touch.locator('#toggleScore').tap()
        assert touch.locator('#chart circle[stroke]').count()==2
        if capture:touch.screenshot(path=capture/'revealed-touch.png',full_page=True)
        touch.locator('#toggleScore').tap()
        touch.reload()
        assert touch.locator('#scoreData').is_hidden()
        assert touch.evaluate('document.documentElement.scrollWidth===innerWidth')
        result.update(mask_hides_routes=True,notes_and_playback_survive_reveal=True,media_mutual_exclusion=True,mobile_touch_and_reload=True)
        browser.close()
        server.shutdown()
    return result


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--capture',type=Path)
    ap.add_argument('--write-demo',action='store_true')
    args=ap.parse_args()
    if args.capture:args.capture.mkdir(parents=True,exist_ok=True)
    print(json.dumps(run(args.capture,args.write_demo),indent=2))
