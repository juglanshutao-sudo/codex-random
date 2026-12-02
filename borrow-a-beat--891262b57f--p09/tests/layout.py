"""Check the reviewed target-size, history and artwork regressions in real Chromium."""
import argparse
import functools
import json
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--evidence',type=Path,default=root/'evidence/v2')
dest=parser.parse_args().evidence
dest.mkdir(exist_ok=True,parents=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
rows=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    for width in [320,360,390,460,660,661,768,900,901,930,931,1024,1280]:
        page=browser.new_page(viewport={'width':width,'height':840},has_touch=width<600)
        page.goto(f'http://127.0.0.1:{server.server_port}')
        size=page.locator('#s0').bounding_box()
        assert size['width']>=44 and size['height']>=44, (width,size)
        assert page.locator('.legend .history button').first.bounding_box()['height']>=44
        font=page.locator('#s0 span').evaluate('(e)=>getComputedStyle(e).fontSize')
        assert int(font[:-2])>=15 and page.evaluate('innerWidth===document.documentElement.scrollWidth')
        before=page.locator('#s0').get_attribute('aria-label')
        page.locator('#s0').click()
        assert page.locator('#s0').get_attribute('aria-label')!=before
        page.get_by_role('group',name='编辑记录').get_by_role('button',name='撤销').click()
        assert page.locator('#s0').get_attribute('aria-label')==before
        page.locator('#redo').click()
        page.reload()
        assert page.locator('#s0').get_attribute('aria-label')!=before
        # On the B-owned first stroke check its dark diamond center, then the pale
        # edge joining the square and line. Its x/y differs from the warm strand.
        colors=page.locator('canvas').evaluate("""c=>{
          const g=c.getContext('2d'),w=c.width,h=c.height,x=w*1.25/18;
          const at=(x,y)=>[...g.getImageData(Math.round(x),Math.round(y),1,1).data.slice(0,3)];
          return {inside:at(x,h*.52),bPath:at(x-13,h*.52),aPath:at(x-13,h*.80)};
        }""")
        assert max(colors['inside'])<90 and abs(colors['bPath'][0]-colors['bPath'][1])<8 and colors['aPath'][0]-colors['aPath'][1]>25, (width,colors)
        if width in (360,1280):
            page.screenshot(path=dest/f'layout-{width}.png')
        rows.append(dict(width=width,cell=size['width'],height=size['height'],label=font,colors=colors))
        page.close()
    browser.close()
server.shutdown()
(dest/'layout.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))
