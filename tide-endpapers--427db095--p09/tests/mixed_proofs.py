"""Import independently assembled action orders and check the four PNG tiles."""
import hashlib
import json
import shutil
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from PIL import Image
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
book = json.loads((root / 'demo/edition.json').read_text())
cases = [
    ('single-comb', [0, 33, 8, 16, 20, 24], [0, 2, 4, 6]),
    ('interleaved-combs', [0, 33, 12, 35, 20, 24], [1, 2, 4, 6]),
    ('first-step-comb', [33, 0, 35, 20], [0, 1, 3, 4]),
    ('last-step-second-comb', [0, 33, 2, 35], [0, 1, 3, 4]),
    ('short-one-drop', [15], [0, 0, 1, 1]),
    ('original-front', list(range(37)), [33,34,35,37]),
    ('original-back', list(range(31)), [27,28,29,31]),
]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
results = []
with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet,directory=root)) as srv, sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    Thread(target=srv.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    page=browser.new_page()
    page.add_init_script(r"""window.labels = []; const f=CanvasRenderingContext2D.prototype.fillText;
        CanvasRenderingContext2D.prototype.fillText=function(s,...p){if (/^\d+ \/ \d+/.test(s)) window.labels.push(s); return f.call(this,s,...p);};""")
    page.goto(f'http://127.0.0.1:{srv.server_port}')
    for name, order, expected in cases:
        sheet = dict(book['sheets'][int(name=='original-back')])
        sheet['ops']=[sheet['ops'][i] for i in order]
        data={**book,'sheets':[sheet,book['sheets'][1]]}
        page.locator('#load').set_input_files({'name':'case.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
        page.wait_for_function('JSON.stringify(book) === JSON.stringify('+json.dumps(data)+')')
        page.evaluate('window.labels=[]')
        with page.expect_download(timeout=120000) as event:
            page.locator('#proof').click()
        png=Path(tmp)/'proof.png';event.value.save_as(png)
        labels=page.evaluate('window.labels')
        actual=[int(s.split()[0]) for s in labels]
        expected_hashes=page.evaluate("""async ({sheet,expected})=>{
          const e=makeMarblingEngine(), hashes=[];
          for(const count of expected){
            const bytes=e.raster({sheet,width:580,height:348,count,samples:2});
            const digest=await crypto.subtle.digest('SHA-256',bytes);
            hashes.push(Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,'0')).join(''));
          } return hashes;
        }""",{'sheet':sheet,'expected':expected})
        with Image.open(png) as im:
            got=[]
            for j in range(4):
                x=32+(j%2)*611;y=104+(j//2)*395
                got.append(hashlib.sha256(im.crop((x,y,x+580,y+348)).convert('RGBA').tobytes()).hexdigest())
        results.append({'case':name,'labels':actual,'expected':expected,'tile_pixels_match':got==expected_hashes,'pass':actual==expected and got==expected_hashes})
    browser.close()
print(json.dumps(results,indent=2))
raise SystemExit(0 if all(r['pass'] for r in results) else 1)
