"""Independent release-candidate probe; run from this project's directory."""
import json, os, shutil, sys, tempfile, threading
from contextlib import contextmanager
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

@contextmanager
def session():
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=Path.cwd()))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        url = f'http://127.0.0.1:{server.server_port}/index.html'
        p = browser.new_page(accept_downloads=True)
        p.goto(url)
        p.set_default_timeout(6000)
        try:
            yield p, Path(work), url, browser
        finally:
            browser.close()
            server.shutdown()

def save(p, button, destination):
    with p.expect_download() as download:
        p.click(button)
    download.value.save_as(destination)

def upload(p, selector, data):
    p.locator(selector).set_input_files({'name':'material.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
import csv, io, wave, zipfile
import numpy as np

if '--baseline' in sys.argv:
    with session() as (p,d,_,__):
        p.set_viewport_size({'width':360,'height':740})
        e=p.locator('#s0');box=e.bounding_box()
        print('baseline W/H',box['width'],box['height'],'relay controls',p.locator('#relay-play').count())
        assert box['width']<44 and not p.locator('#relay-play').count()
    raise SystemExit

with session() as (p, d, _, __):
    # Two attacks on the first and last subdivision expose entry and phase errors.
    doc={'version':1,'bpm':150,'voices':['palm','tap'],'bars':['A'+'-'*14+'B']*4}
    upload(p,'#infile',doc);p.wait_for_function("document.querySelector('#tempo').value==='150'")
    p.select_option('#relay-voice','B')
    assert '16 格' in p.inner_text('#relay-entry')
    p.click('#relay-play')
    p.wait_for_function("document.querySelector('#relay-status').textContent.includes('接替演奏')",timeout=10000)
    print('live:',p.inner_text('#relay-status'),p.inner_text('#relay-entry'))
    save(p,'#relay-save',d/'practice.zip')
    with zipfile.ZipFile(d/'practice.zip') as z:
        assert not z.testzip()
        rows=list(csv.DictReader(io.StringIO(z.read('relay-cues.csv').decode())))
        with wave.open(io.BytesIO(z.read('relay.wav'))) as w:
            assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(22050,2,2)
            audio=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(int).reshape(-1,2)
    beat=22050*60//150;period=4*beat
    assert len(audio)==5*period and len(rows)==12
    assert [int(r['sample']) for r in rows[:4]]==list(range(0,period,beat))
    chunks=[audio[j*period:(j+1)*period] for j in range(1,5)]
    for chunk,gain in zip(chunks,[1,.25,0,1]):
        assert np.array_equal(chunk[:,0],chunks[0][:,0])
        assert abs(chunk[:,1]-chunks[0][:,1]*gain).max()<=1
    peaks=[abs(ch[:,1]).max().item() for ch in chunks]
    entries=[int(r['sample']) for r in rows if r['voice']=='B']
    assert entries==[(16*i+15)*beat//4 for i in range(1,5)]
    print('frames',len(audio),'target channel peaks',peaks,'first-target frames',entries)
    assert peaks[2]==0 and peaks[3]==peaks[0]
    p.set_viewport_size({'width':360,'height':740})
    box=p.locator('#s0').bounding_box();print('mobile hit W/H',box['width'],box['height'])
    assert min(box['width'],box['height'])>=44
