from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
import sys,json,io,wave
import numpy as np
from playwright.sync_api import sync_playwright
out=Path(__file__).resolve().parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=sys.argv[1]))
Thread(target=server.serve_forever,daemon=True).start()
def emit(**values):print(json.dumps(values,ensure_ascii=False),flush=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1024,'height':768})
    errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
    page.goto(f'http://127.0.0.1:{server.server_port}/')
    def get(s):return page.locator(s).inner_text()
    def download(s):
        with page.expect_download() as dl:page.click(s)
        return dl.value.path().read_bytes()
    def samples(raw):
        with wave.open(io.BytesIO(raw)) as snd:
            assert snd.getnchannels()==2 and snd.getframerate()==24000
            return np.frombuffer(snd.readframes(snd.getnframes()),dtype='<i2').reshape((-1,2))
    page.select_option('#loops','1');page.click('#play');page.wait_for_function("document.querySelector('#play').textContent.includes('暂停')")
    page.wait_for_timeout(350);emit(start=get('#play'),live=page.locator('.beat.live').inner_text())
    for i in range(4):page.locator('.track button').nth(i).click()
    muted=samples(download('#audio'));assert np.all(muted==0)
    emit(afterAllMuteTransport=get('#play'),onScreenCoverage=get('#coverage'),afterAllMuteMax=int(np.abs(muted).max()),samples=len(muted),pressed=page.locator('.track button').evaluate_all("es=>es.map(e=>e.getAttribute('aria-pressed'))"))
    page.screenshot(path=out/'silence-coverage.png',full_page=True)
    for i in range(4):page.locator('.track button').nth(i).click()
    orig=samples(download('#audio'));assert orig.any()
    page.get_by_label('声部 4 入场').select_option('1')
    cov=get('#coverage');emit(changedPhase=cov);assert '空拍 2 格' in cov and '合击 2 格' in cov
    track=download('#audio');changed=samples(track);assert np.any(changed!=orig)
    (out/'phase1-one-loop.wav').write_bytes(track)
    c=json.loads(download('#proof'));emit(certificate=c,audioPeakChannels=np.abs(changed).max(axis=0).tolist())
    page.set_viewport_size({'width':320,'height':568})
    page.locator('.gridscroll').hover();page.mouse.wheel(1000,0);page.wait_for_timeout(300)
    page.locator('.beat').last.click();emit(mobileBeat=get('#readout'),mobileWidth=page.evaluate('document.documentElement.scrollWidth'))
    page.screenshot(path=out/'mobile-last-beat.png',full_page=True)
    data=download('#save');page.select_option('#piece','2')
    page.locator('#file').set_input_files({'name':'custom.json','mimeType':'application/json','buffer':data})
    page.wait_for_function("document.querySelector('#scoreTitle').textContent==='榉木接力'");assert cov==get('#coverage')
    page.reload();assert cov==get('#coverage')
    emit(importReload=True,errors=errs)
    browser.close()
server.shutdown()
