"""Record real Playwright frames and encode a short, silent walkthrough with FFmpeg."""
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
from functools import partial
import json
import subprocess
import sys
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests'))
from browser_flow import Handler, keyboard

def main():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=root))
    Thread(target=server.serve_forever,daemon=True).start()
    proofs=json.loads((root/'evidence/campaign.json').read_text())
    with TemporaryDirectory() as temp, sync_playwright() as p:
        out=Path(temp); timings=[];browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1080,'height':710},reduced_motion='reduce')
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        def frame(seconds):
            name=f'frame-{len(timings):02d}.png'
            page.screenshot(path=str(out/name));timings.append((name,seconds))
        for stage in [0,1]:
            keyboard(page,proofs[stage]['route']);page.locator('#next').click()
        frame(1.6)
        for d in proofs[2]['route']:
            keyboard(page,d);frame(.30)
        frame(1.8);browser.close()
        script=''.join(f"file '{name}'\nduration {t}\n" for name,t in timings)+f"file '{timings[-1][0]}'\n"
        (out/'timeline.txt').write_text(script)
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(out/'timeline.txt'),'-vf','fps=12','-pix_fmt','yuv420p','-c:v','libvpx-vp9','-crf','37','-b:v','0',str(root/'examples/two-bills.webm')],check=True)
        print(f'{len(timings)} real browser frames, {sum(x[1] for x in timings):.1f}s planned; output examples/two-bills.webm')
    server.shutdown()
if __name__=='__main__':main()
