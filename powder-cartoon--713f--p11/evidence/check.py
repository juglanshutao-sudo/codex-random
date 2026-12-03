"""Independent SVG reader and browser exercise. Run from the project root."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
import json, tempfile, sys, xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv)>1 else Path(tempfile.mkdtemp(prefix='nocturnes-check-'))
OUT.mkdir(exist_ok=True,parents=True)
N = {'s': 'http://www.w3.org/2000/svg'}
def inspect(svg):
    root = ET.parse(svg).getroot()
    ids = {n.attrib['id'] for n in root.iter() if 'id' in n.attrib}
    uses = root.findall('.//s:use', N)
    assert all(u.attrib['href'][1:] in ids for u in uses)
    return root, len(uses)
def groups(root):
    return {g.attrib['data-separation']:g for g in root.iter() if 'data-separation' in g.attrib}
counts={}
for p in sorted((ROOT/'plates').glob('*.svg')):
    doc,uses=inspect(p)
    counts[p.name]=uses
proof=groups(inspect(ROOT/'plates/luna-proof.svg')[0])
for color in 'AB':
    template,uses=inspect(ROOT/f'plates/luna-pin{color}.svg')
    source=groups(template)
    assert len(source[color])==len(proof[color])
    assert len(source['B' if color=='A' else 'A'])==0
    assert template.get('width')=='200mm'
    assert [(e.get('cx'),e.get('cy')) for e in source[color]]==[(e.get('x'),e.get('y')) for e in proof[color]]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(server.server_port)+'/'
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1280,'height':900},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    page.goto(base+'index.html')
    page.screenshot(path=OUT/'desktop.png')
    current=page.locator('#field').inner_html()
    for name in ['drawing','pins','proof']:
        page.locator(f'[data-stage="{name}"]').click()
        assert page.locator(f'[data-stage="{name}"]').get_attribute('aria-pressed')=='true'
    for name in ['tiger','sphinx','luna']:
        page.locator(f'[data-moth="{name}"]').click()
        assert name in page.locator('#field svg[aria-label]').get_attribute('aria-label').lower() or page.locator('[data-moth="'+name+'"]').get_attribute('aria-pressed')=='true'
    assert current==page.locator('#field').inner_html()
    for name,value in [('spacing','1.55'),('spread','0.83'),('dx','2.7'),('dy','-0.9')]:
        page.locator('#'+name).fill(value)
        page.wait_for_function('([id,v])=>Number(document.querySelector("#v-"+id).value.split(" ")[0])===Number(v)',arg=[name,value])
    page.locator('#compare').click()
    assert page.locator('#field [data-separation="B"]').first.get_attribute('transform')=='translate(0 0)'
    assert page.locator('#field [data-separation="B"]').last.get_attribute('transform')=='translate(8.64 -2.88)'
    page.screenshot(path=OUT/'compare.png')
    downloaded={}
    for mode in ['pinA','pinB','proof','triptych','recipe']:
        with page.expect_download() as dl:
            page.locator('[data-export="'+mode+'"]').click()
        download=dl.value; f=Path(tmp)/download.suggested_filename; download.save_as(f); downloaded[mode]=f
        if mode!='recipe': inspect(f)
    page.locator('#reset').click()
    page.locator('#import').set_input_files(downloaded['recipe'])
    page.wait_for_function('document.getElementById("dx").value==="2.7"')
    assert '8.64 -2.88' in page.locator('#field [data-separation="B"]').get_attribute('transform')
    restored=page.locator('#field svg').evaluate('(e)=>e.outerHTML')
    page.locator('#import').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"spread":0}'})
    page.locator('#status').get_by_text('配方读取失败。',exact=False).wait_for()
    assert restored==page.locator('#field svg').evaluate('(e)=>e.outerHTML')
    page.locator('#reset').click()
    page.set_viewport_size({'width':390,'height':844});page.evaluate('window.scrollTo(0,0)')
    page.wait_for_timeout(400);page.screenshot(path=OUT/'mobile.png',full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    page.goto(base+'plates/luna-triptych.svg')
    assert page.locator('svg > svg').count()==3
    assert not errors,errors
    browser.close()
print(json.dumps({'svg_use_counts':counts,'matrix':'stage ×3; moth ×3; adjust ×4; pair registration; 5 downloads; valid and invalid import; mobile width; triptych reopened','page_errors':errors},ensure_ascii=False,indent=2))
