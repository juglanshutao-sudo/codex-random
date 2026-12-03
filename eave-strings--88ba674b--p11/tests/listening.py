"""Verify real angle strokes, audible directions, monitor/solo export and JSON portability."""
import json, pathlib, tempfile, argparse, hashlib, wave
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import numpy as np
from playwright.sync_api import sync_playwright
from flow import ROOT,TAP

def save(page,button,path):
    with page.expect_download() as picked: page.locator(button).click()
    picked.value.save_as(path)

def open_score(page,data):
    page.locator('#files').click()
    page.locator('#import').set_input_files(dict(name='take.json',mimeType='application/json',buffer=json.dumps(data).encode()))
    page.wait_for_function('!document.querySelector("#file-dialog").open')
    page.locator('#wav:enabled').wait_for()

def download_score(page,target):
    page.locator('#files').click();save(page,'#save',target);page.locator('button[aria-label="关闭"]').click()
    return json.loads(target.read_text())

def measurements(path,t):
    with wave.open(str(path)) as f:
        rate=f.getframerate();pcm=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2)/32768
    clip=pcm[int((t-.125)*rate):int((t+.125)*rate)]
    rms=np.sqrt(np.mean(clip**2,axis=0)).tolist()
    spec=np.abs(np.fft.rfft(clip.mean(axis=1)*np.hanning(len(clip))))
    return dict(left_right=rms,peak_hz=float(np.argmax(spec)*rate/len(clip)),sha=hashlib.sha256(path.read_bytes()).hexdigest())

def stroke(page,a,b,steps):
    pad=page.locator('#draw');pad.scroll_into_view_if_needed();box=pad.bounding_box()
    def point(p):
        i,d=p
        return box['x']+box['width']*i/96,box['y']+4+(1-d/360)*(box['height']-8)
    page.mouse.move(*point(a));page.mouse.down();page.mouse.move(*point(b),steps=steps);page.mouse.up()
    page.locator('#wav:enabled').wait_for()

def run(out,url):
    out.mkdir(parents=True,exist_ok=True)
    base=json.loads((ROOT/'samples'/'through-draft.json').read_text())
    base['wind']=[[.64,350] for _ in base['wind']]
    result={}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',ignore_default_args=['--mute-audio'],args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1160,'height':900});page.add_init_script(TAP)
        page.goto(url);page.locator('[data-mode=angle]').click()
        for style,events in [('short',1),('short',18),('long',1),('long',18)]:
            open_score(page,base)
            page.locator('#path').select_option(style);stroke(page,(24,350),(72,10),events)
            label=f'{style}-{events}'
            score=download_score(page,out/(label+'.json'))
            midpoint=score['wind'][48][1]
            if style=='short': assert min(midpoint,360-midpoint)<2,midpoint
            else: assert abs(midpoint-180)<2,midpoint
            save(page,'#wav',out/(label+'.wav'))
            metrics=measurements(out/(label+'.wav'),8)
            l,r=metrics['left_right']
            if style=='short':assert l>2*r and abs(metrics['peak_hz']-588)<5
            else:assert r>l and abs(metrics['peak_hz']-698)<5
            result[label]=dict(points=[score['wind'][i][1] for i in (24,48,72)],**metrics)
        for style in ['short','long']:
            assert result[style+'-1']['sha']==result[style+'-18']['sha']
        # Two intentional segments, then use keyboard anchors to rewrite them as a short arc.
        open_score(page,base);page.locator('#path').select_option('short')
        stroke(page,(24,350),(48,180),4);stroke(page,(48,180),(72,10),4)
        segmented=download_score(page,out/'segmented.json')
        assert abs(segmented['wind'][48][1]-180)<2
        pad=page.locator('#draw');pad.focus()
        for _ in range(8):pad.press('Shift+ArrowLeft')
        pad.press('Enter')
        for _ in range(8):pad.press('Shift+ArrowRight')
        pad.press('Enter');page.locator('#wav:enabled').wait_for()
        kb=download_score(page,out/'keyboard.json')
        assert min(kb['wind'][48][1],360-kb['wind'][48][1])<2
        result['segmented_and_keyboard']=[segmented['wind'][48][1],kb['wind'][48][1]]
        mobile=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,reduced_motion='reduce')
        mobile.add_init_script(TAP+'''
const originalStart=AudioBufferSourceNode.prototype.start;
AudioBufferSourceNode.prototype.start=function(...args){window.lastPlayedBuffer=this.buffer;return originalStart.apply(this,args);};
''');mobile.goto(url);mobile.locator('#wav:enabled').wait_for()
        mobile.get_by_role('button',name='独听竹弦').tap();mobile.locator('#locate:enabled').wait_for()
        mobile.locator('#locate').tap();peak=float(mobile.locator('#seek').input_value())
        mobile.locator('#play').tap();mobile.wait_for_function('readMeter()>.01')
        result['solo_playback_tap_rms']=mobile.evaluate('readMeter()')
        mobile.locator('#play').tap();save(mobile,'#wav',out/'bamboo.wav')
        assert '竹弦独听' in mobile.locator('#wav').inner_text()
        solo=download_score(mobile,out/'bamboo.json');assert solo['solo']==1 and solo['format']=='eave-score/2'
        sm=measurements(out/'bamboo.wav',peak);result['solo']=dict(peak_time=peak,**sm)
        # Re-encode the two channel arrays from the AudioBuffer actually started above.
        # Compare the PCM payload to the download byte for byte, independently of its RIFF header.
        live_hash=mobile.evaluate('''async () => {
          const l=lastPlayedBuffer.getChannelData(0),r=lastPlayedBuffer.getChannelData(1);
          const v=new DataView(new ArrayBuffer(l.length*4));
          for(let i=0;i<l.length;i++){v.setInt16(i*4,Math.round(l[i]*32767),true);v.setInt16(i*4+2,Math.round(r[i]*32767),true);}
          return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",v.buffer)),x=>x.toString(16).padStart(2,"0")).join("");
        }''')
        file_hash=hashlib.sha256((out/'bamboo.wav').read_bytes()[44:]).hexdigest()
        assert file_hash==live_hash
        result['live_solo_buffer_pcm_sha']=live_hash
        assert sm['left_right'][1]>2*sm['left_right'][0] and abs(sm['peak_hz']-1100)<5
        mobile.locator('[data-mode=angle]').tap();mobile.evaluate('scrollTo(0,0)')
        mobile.screenshot(path=out/'mobile-listening.png',full_page=True)
        assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
        mobile.get_by_role('button',name='听全部弦').tap();mobile.locator('#wav:enabled').wait_for()
        save(mobile,'#wav',out/'ensemble.wav')
        assert hashlib.sha256((out/'ensemble.wav').read_bytes()).hexdigest()==hashlib.sha256((ROOT/'samples/through-draft.wav').read_bytes()).hexdigest()
        open_score(page,solo);assert page.get_by_role('button',name='独听竹弦').get_attribute('aria-pressed')=='true'
        save(page,'#wav',out/'reopen-solo.wav');assert (out/'reopen-solo.wav').read_bytes()==(out/'bamboo.wav').read_bytes()
        result['solo_reopened_identical']=True;result['ensemble_restored_identical']=True
        browser.close()
    return result

if __name__=='__main__':
    args=argparse.ArgumentParser();args.add_argument('--out',type=pathlib.Path)
    with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=ROOT)) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        print(json.dumps(run(args.parse_args().out or pathlib.Path(tmp),f'http://127.0.0.1:{server.server_port}'),indent=2))
        server.shutdown()
