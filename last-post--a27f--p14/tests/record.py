"""Capture one complete actual browser run. Encode its settled interaction states as a tour."""
import shutil,subprocess,tempfile
from pathlib import Path
from threading import Thread
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as p:
    tmp=Path(tmp)
    b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    tab=b.new_page(viewport={'width':1280,'height':860});tab.goto(f'http://127.0.0.1:{server.server_port}/')
    rows=[]
    def capture(seconds):
        f=tmp/f'{len(rows)}.png';tab.screenshot(path=str(f));rows.extend([f"file '{f.name}'",f'duration {seconds}'])
    capture(2)
    tab.locator('[data-view=schedule]').click();tab.locator('nav').evaluate("e=>e.scrollIntoView()");capture(2)
    tab.locator('[data-view=desk]').click()
    for a in ['ride-postquay','give-fast','ride-quaypress','give-slow','walk-light','give-fast']:
        tab.locator(f'[data-act="{a}"]').click()
        tab.locator('nav').evaluate("e=>e.scrollIntoView()")
        capture(2.5)
    assert tab.locator('h2').inner_text()=='最后一枚邮戳'
    assert tab.locator('.digits').inner_text()=='00:09'
    tab.locator('[data-view=journal]').click();capture(2)
    b.close()
    (tmp/'list.txt').write_text('\n'.join(rows+[rows[-2]])+'\n')
    out=root/'examples'/'night-shift.webm'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-f','concat','-safe','0','-i',str(tmp/'list.txt'),'-vf','fps=8','-c:v','libvpx-vp9','-crf','36','-b:v','0','-threads','2','-y',str(out)],check=True)
    print('Nine real Chromium frames; walking alternative with slow foundry handoff, final signature 00:09.')
    subprocess.run(['ffprobe','-v','error','-show_entries','format=duration,size','-of','default=nw=1',str(out)],check=True)
server.shutdown()
