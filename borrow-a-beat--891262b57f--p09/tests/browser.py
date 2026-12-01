"""Run the public desk in real Chromium. Only test dependency is Python Playwright."""
import argparse
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import array
import base64
import io
import json
import os
import shutil
import tempfile
import wave
import zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--evidence', type=Path, default=ROOT/'evidence/v3')
args = parser.parse_args()
target = args.evidence.resolve()
target.mkdir(parents=True, exist_ok=True)

def pcm(data):
    with wave.open(io.BytesIO(data)) as w:
        assert w.getsampwidth() == 2 and w.getframerate() == 22050
        return w.getnchannels(), array.array('h',w.readframes(w.getnframes()))

class SilentHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SilentHandler,directory=ROOT))
threading.Thread(target=server.serve_forever,daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}'
results = dict(browser=None, errors=[])
with tempfile.TemporaryDirectory() as folder, sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    results['browser'] = browser.version
    desktop = browser.new_context(viewport={'width':1280,'height':900}, locale='zh-CN')
    page = desktop.new_page()
    page.on('pageerror',lambda e:results['errors'].append(str(e)))
    # Observe the actual AudioContext source, with its normal destination still connected.
    page.add_init_script("""window.audioProbe=[];
    const orig=AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start=function(...args){
      const analyser=this.context.createAnalyser(); analyser.fftSize=256;this.connect(analyser);
      const data=new Float32Array(256), record={channels:this.buffer.numberOfChannels,frames:this.buffer.length,peak:0};
      window.audioProbe.push(record); window.playedBuffer=this.buffer;
      const checksum=ch=>{
        let hash=2166136261; for(const v of ch)hash=Math.imul(hash^(Math.round(v*32768)&65535),16777619)>>>0;
        return hash;
      };
      record.hashes=Array.from({length:this.buffer.numberOfChannels},(_,i)=>checksum(this.buffer.getChannelData(i)));
      const timer=setInterval(()=>{analyser.getFloatTimeDomainData(data);record.peak=Math.max(record.peak,...data.map(Math.abs));},5);
      this.addEventListener('ended',()=>{clearInterval(timer);analyser.disconnect();});
      return orig.apply(this,args);
    }""")
    page.goto(url)
    page.screenshot(path=target/'desktop.png',full_page=True)
    page.get_by_role('button',name='第3段 穿梭').click()
    cell=page.locator('#s0')
    start=cell.get_attribute('aria-label')
    cell.focus()
    page.keyboard.press('Enter')
    moved=cell.get_attribute('aria-label')
    assert start!=moved and moved.endswith('乙')
    page.get_by_role('button',name='撤销').click()
    assert cell.get_attribute('aria-label')==start
    page.get_by_role('button',name='重做').click()
    assert cell.get_attribute('aria-label')==moved
    page.get_by_role('button',name='改写动机').click()
    page.locator('#s1').click()
    page.get_by_role('button',name='交接击点').click()
    page.locator('#tempo').fill('200')
    page.locator('#tempo').press('Tab')
    page.locator('#voice-A').select_option('palm')
    page.locator('#voice-B').select_option('tap')
    page.reload()
    assert page.locator('#tempo').input_value()=='200'
    assert page.locator('#voice-A').input_value()=='palm'
    assert page.locator('#s1').is_enabled()
    page.get_by_role('button',name='第3段 穿梭').click()
    assert cell.get_attribute('aria-label')==moved
    for track in ('A','B','duet'):
        page.locator('#track').select_option(track)
        page.locator('#play').click()
        page.wait_for_function("window.audioProbe.at(-1)?.peak>0")
        page.wait_for_selector('.cell.playing', timeout=8000)
        assert '拍' in page.locator('#clock').inner_text()
        if track=='duet':
            page.wait_for_function("document.querySelector('#play').innerText.includes('试听')",timeout=8000)
        else:
            page.locator('#play').click()
        assert page.locator('#play').inner_text()=='▶ 试听'
    results['audition'] = page.evaluate('window.audioProbe')
    assert [s['channels'] for s in results['audition']]==[1,1,2]
    page.locator('#scope').select_option('all')
    page.locator('#play').click()
    page.wait_for_function("document.querySelector('#bar-title').innerText==='应答' && document.querySelector('.playing')",timeout=8000)
    page.locator('#play').click()
    assert not page.locator('.playing').count()
    page.locator('#tempo').fill('250')
    page.locator('#tempo').press('Tab')
    assert page.locator('#tempo').input_value()=='200'
    original=page.evaluate("localStorage.getItem('borrow-a-beat:v1')")
    page.locator('#infile').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{}'})
    page.wait_for_selector('text=载入失败',timeout=2000)
    assert page.evaluate("localStorage.getItem('borrow-a-beat:v1')")==original
    with page.expect_download() as waiter:
        page.locator('#download').click()
    path=Path(folder)/'pack.zip'
    waiter.value.save_as(path)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        mix,lr=pcm(z.read('duet.wav')); a,left=pcm(z.read('part-A.wav')); b,right=pcm(z.read('part-B.wav'))
        assert (mix,a,b)==(2,1,1) and lr[::2]==left and lr[1::2]==right
        saved=z.read('composition.json')
        assert json.loads(saved)==json.loads(original)
        assert len(z.read('cue-sheet.csv').splitlines())==41
        for voice in ('A','B'):
            printable=desktop.new_page()
            printable.set_content(z.read(f'score-{voice}.html').decode())
            assert printable.locator('section').count()==4
            printable.pdf(path=Path(folder)/f'{voice}.pdf',prefer_css_page_size=True)
            assert (Path(folder)/f'{voice}.pdf').stat().st_size>1000
            printable.close()
        results['download']={'entries':z.namelist(),'frames':len(left),'channel_mismatches':0,'events':40,'crc':'pass'}
    page.evaluate("localStorage.setItem('borrow-a-beat:v1','{')")
    page.reload()
    assert page.locator('#tempo').input_value()=='113'
    assert '无法读取' in page.locator('#notice').inner_text()
    page.locator('#infile').set_input_files({'name':'composition.json','mimeType':'application/json','buffer':saved})
    page.wait_for_function("document.querySelector('#tempo').value==='200'")
    page.locator('#undo').click()
    assert page.locator('#tempo').input_value()=='113'
    # Select B's delayed opening and follow the four passes via keyboard and status.
    page.get_by_role('button',name='第1段 递出').click()
    page.locator('#relay-voice').select_option('B')
    page.locator('#tempo').fill('200')
    page.locator('#tempo').press('Tab')
    assert '第 13 格' in page.locator('#relay-entry').inner_text()
    page.locator('#relay-play').focus()
    page.keyboard.press('Enter')
    for index,name in enumerate(['听示范','轻声跟奏','接替演奏','合奏校对']):
        page.wait_for_function("name=>document.querySelector('#relay-status').textContent.endsWith(name)",arg=name,timeout=7000)
        assert page.locator('.passes [aria-current=step]').inner_text()==name
        if index==2:
            page.locator('.relay').screenshot(path=target/'relay-phase.png')
    page.wait_for_function("document.querySelector('#relay-status').textContent.includes('练习结束')",timeout=7000)
    probe=page.evaluate('window.audioProbe.at(-1)')
    assert probe['peak']>0
    with page.expect_download() as pack:
        page.locator('#relay-save').click()
    pack.value.save_as(Path(folder)/'relay.zip')
    with zipfile.ZipFile(Path(folder)/'relay.zip') as z:
        assert z.testzip() is None
        _, lr=pcm(z.read('relay.wav'))
        channels=[lr[::2],lr[1::2]]
        def checksum(channel):
            h=2166136261
            for value in channel:h=((h^(value&65535))*16777619)&0xffffffff
            return h
        assert [checksum(ch) for ch in channels]==probe['hashes']
        mismatches=page.evaluate("""parts=>parts.map((encoded,i)=>{
          const binary=atob(encoded), samples=window.playedBuffer.getChannelData(i);
          if(binary.length!==samples.length*2)throw Error('frame count differs');
          let different=0;
          for(let j=0;j<samples.length;j++){
            const word=binary.charCodeAt(2*j)|(binary.charCodeAt(2*j+1)<<8);
            if((Math.round(samples[j]*32768)&65535)!==word)different++;
          }
          return different;
        })""", [base64.b64encode(ch.tobytes()).decode() for ch in channels])
        assert mismatches==[0,0]
        countin=round(16*22050*15/200)
        assert channels[0][:countin]==channels[1][:countin]
        muted_start=round(48*22050*15/200)
        muted_end=round(64*22050*15/200)
        assert not any(channels[1][muted_start:muted_end]) and any(channels[0][muted_start:muted_end])
        import csv
        cues=list(csv.DictReader(io.StringIO(z.read('relay-cues.csv').decode())))
        for row in cues[4:]:
            phase,slot=int(row['phase']),int(row['slot'])-1
            assert int(row['sample'])==((phase*16+slot)*22050*15+100)//200
            assert float(row['guide_gain'])==([1,.25,0,1][phase-1] if row['voice']=='B' else 1)
        results['relay']={'browser_pcm_hashes':probe['hashes'],'export_pcm_mismatches':mismatches,'target':'B','entry_slot':13,'zero_guide_interval':[muted_start,muted_end],'events':len(cues)-4,'pass_updates':4}
    page.locator('#relay-play').click()
    page.locator('#play').click()
    assert page.locator('#relay-play').inner_text()=='▶ 开始接替'
    page.locator('#play').click()
    assert not page.locator('.passes [aria-current=step]').count()
    mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce')
    mob=mobile.new_page();mob.on('pageerror',lambda e:results['errors'].append(str(e)))
    mob.goto(url)
    mob.get_by_role('button',name='第2段 应答').tap()
    mob.locator('#s0').tap()
    assert mob.locator('#s0').get_attribute('aria-label').endswith('乙')
    mob.locator('#track').select_option('B')
    mob.locator('#play').tap()
    mob.wait_for_selector('.cell.playing',timeout=9000)
    mob.locator('#play').tap()
    mob.locator('#relay-voice').select_option('A')
    mob.locator('#relay-play').tap()
    mob.wait_for_function("document.querySelector('#relay-status').textContent.includes('听示范')",timeout=7000)
    mob.locator('#relay-play').tap()
    mob.locator('#undo').tap()
    assert mob.locator('#s0').get_attribute('aria-label').endswith('甲')
    mob.wait_for_function("document.querySelector('#notice').textContent === ''",timeout=8000)
    mob.evaluate('scrollTo(0,0)')
    mob.screenshot(path=target/'mobile.png',full_page=True)
    assert mob.evaluate('document.documentElement.scrollWidth===innerWidth')
    results['mobile']={'width':390,'touch_transfer_undo':True,'solo_preview':True,'horizontal_overflow':False}
    results['recovery']=['persisted on reload','out of range restored','rejected malformed file','damaged saved state recovered','ZIP score imported','undo import']
    browser.close()
server.shutdown()
assert not results['errors']
(target/'browser.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(results,ensure_ascii=False,indent=2))
