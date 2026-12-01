"""Exercise the real studio in Chromium. Use --capture to refresh repository evidence."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
NS = {'s': 'http://www.w3.org/2000/svg'}
capture = argparse.ArgumentParser()
capture.add_argument('--capture', action='store_true')
args = capture.parse_args()
evidence = ROOT / 'evidence'
report = {'browser_errors': [], 'flows': []}

@contextmanager
def serve(folder):
    class Silent(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Silent, directory=str(folder)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}/'
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

with sync_playwright() as pw, tempfile.TemporaryDirectory() as temp, serve(ROOT) as url, serve(temp) as downloads_url:
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox'])
    report['chromium'] = browser.version
    page = browser.new_page(viewport={'width': 1440, 'height': 960}, device_scale_factor=1)
    page.on('pageerror', lambda e: report['browser_errors'].append(str(e)))
    page.goto(url)
    stage = page.locator('#stage')
    assert stage.locator('svg').count() == 1
    original = stage.inner_html()
    if args.capture:
        page.screenshot(path=evidence/'desktop-final.png', full_page=True)
    def settings():
        return json.loads(stage.locator('metadata').text_content())
    assert settings()['crossings'] == 3
    page.get_by_role('button', name='Field notes').click()
    assert page.get_by_role('dialog').is_visible()
    page.keyboard.press('Escape')
    assert not page.get_by_role('dialog').count()
    for name, count in [('Figure eight', 4), ('Cinquefoil', 5), ('Eight-nineteen', 8), ('Trefoil', 3)]:
        page.get_by_role('button', name=name, exact=True).click()
        assert settings()['crossings'] == count
    report['flows'].append('Four specimen plates and accessible field notes')
    stage.focus()
    stage.press('ArrowRight')
    page.wait_for_function("document.querySelector('#angles').value.includes('AZ 3°')")
    stage.press('Shift+ArrowUp')
    page.wait_for_function("document.querySelector('#angles').value.includes('TILT 15°')")
    bounds = stage.bounding_box()
    cx, cy = bounds['x']+bounds['width']/2, bounds['y']+bounds['height']/2
    page.mouse.move(cx, cy)
    page.mouse.down()
    page.mouse.move(cx+40, cy+20, steps=3)
    page.mouse.up()
    page.wait_for_function("document.querySelector('#angles').value.includes('AZ 23°')")
    report['flows'].append('Arrow, Shift+arrow and pointer drag update camera')
    page.get_by_role('button',name='Axial',exact=True).click()
    for _ in range(6):
        stage.press('Shift+ArrowUp')
    page.wait_for_selector('#warning:visible')
    assert page.locator('#freeze').is_disabled()
    page.get_by_role('button',name='Oblique').click()
    assert page.locator('#freeze').is_enabled()
    report['flows'].append('Degenerate projection blocks freeze and recovers with preset')
    page.get_by_role('button',name='Mirror projection').click()
    page.locator('#gap').focus()
    page.keyboard.press('End')
    page.get_by_role('button',name='Oxblood').click()
    page.locator('#layout').select_option('open')
    before = settings()
    assert before['ink']=='rose' and before['layout']=='open' and before['gap']==12 and before['mirror']
    page.locator('#freeze').click()
    assert page.locator('#freeze-dialog').is_visible()
    contents=[]
    for index in range(2):
        with page.expect_download() as waiter:
            page.locator('#download').click()
        download=waiter.value
        dst=Path(temp)/f'plate-{index}.svg'
        download.save_as(dst)
        contents.append(dst.read_bytes())
    assert contents[0] == contents[1]
    root=ET.fromstring(contents[0])
    assert json.loads(root.find('s:metadata',NS).text)==before
    assert root.get('viewBox')=='0 0 800 600'
    assert len(root.findall('.//s:path',NS))>=11 and not root.findall('.//s:image',NS)
    page.locator('#edit').click()
    assert settings()==before
    report['flows'].append('Mirror, gap, palette, open layout, freeze, deterministic vector export, return to studio')
    report['export_sha256']=hashlib.sha256(contents[0]).hexdigest()
    # Opening the downloaded file also checks that the SVG is standalone.
    page.goto(downloads_url + dst.name)
    assert page.locator('svg').evaluate('(s) => s.getBBox().width') == 800
    report['flows'].append('Downloaded SVG independently reopens as a vector plate')
    page.goto(url)
    exported_presets=[]
    for name in ['Trefoil','Figure eight','Cinquefoil','Eight-nineteen']:
        page.get_by_role('button',name=name,exact=True).click()
        for view in ['Axial','Oblique','Low']:
            page.get_by_role('button',name=view,exact=True).click()
            # Measure the serialized line segments in the actual downloaded artwork
            # (not the renderer’s uncut polygon).
            hit_points = page.evaluate("() => live.analysis.hits.map(h=>[h.x,h.y])")
            page.locator('#freeze').click()
            with page.expect_download() as waiter:
                page.locator('#download').click()
            path=Path(temp)/'projection.svg'
            waiter.value.save_as(path)
            svg=ET.fromstring(path.read_bytes())
            meta=json.loads(svg.find('s:metadata',NS).text)
            assert meta['crossings']==len(hit_points) and not meta['issues']
            cable=svg.find(".//s:g[@stroke-linecap='butt']/s:path",NS)
            distances=page.evaluate("""([hits,path]) => {
                const strips=path.split('M').slice(1).map(run=>run.split('L').map(pt=>pt.split(' ').map(Number)));
                return hits.map(([x,y])=>{
                  let best=Infinity;
                  for(const strip of strips) for(let i=1;i<strip.length;i++){
                    const [a,b]=strip[i-1],[c,d]=strip[i], dx=c-a,dy=d-b;
                    const t=Math.max(0,Math.min(1,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy||1)));
                    best=Math.min(best,Math.hypot(a+t*dx-x,b+t*dy-y));
                  }
                  return best;
                });
              }""",[hit_points,cable.get('d')])
            assert max(distances)<.012,(name,view,distances)
            exported_presets.append({'specimen':name,'view':view,'crossings':len(hit_points),
                                     'max_centerline_error':round(max(distances),5)})
            if args.capture and name=='Figure eight' and view=='Low':
                (evidence/'figure-eight-low.svg').write_bytes(path.read_bytes())
                page.screenshot(path=evidence/'frozen-final.png')
            page.locator('#edit').click()
    report['exported_presets']=exported_presets
    report['flows'].append('Every specimen and preset frozen, downloaded and parsed: upper strand ink at each crossing')
    page.get_by_role('button',name='Inspect crossings').click()
    assert page.locator('#which-crossing').text_content().startswith('1 / 11')
    page.get_by_role('button',name='Next crossing').click()
    assert page.locator('#which-crossing').text_content().startswith('2 / 11')
    assert page.locator('#stage [data-inspection]').count()==1
    page.locator('#freeze').click()
    assert page.locator('#frozen-image [data-inspection]').count()==0
    page.locator('#edit').click()
    assert page.locator('#fit-note').is_visible()
    report['flows'].append('Crossing inspection follows selection, reports angle, stays out of export; fitted gap displayed')
    mobile=browser.new_page(**pw.devices['Pixel 7'], reduced_motion='reduce')
    mobile.on('pageerror', lambda e: report['browser_errors'].append(str(e)))
    mobile.goto(url)
    mobile.locator('#stage svg').wait_for()
    width=mobile.evaluate('window.innerWidth')
    assert mobile.evaluate('document.documentElement.scrollWidth')==width
    if args.capture:
        mobile.screenshot(path=evidence/'mobile-final.png',full_page=True)
    client=mobile.context.new_cdp_session(mobile)
    box=mobile.locator('#stage').bounding_box()
    x=box['x']+box['width']/2
    y=box['y']+box['height']/2
    for event, points in [('touchStart',[{'x':x,'y':y}]),('touchMove',[{'x':x+54,'y':y-20}]),('touchEnd',[])]:
        client.send('Input.dispatchTouchEvent',{'type':event,'touchPoints':points})
    mobile.wait_for_function("document.querySelector('#angles').value.includes('AZ 27°')")
    mobile.get_by_role('button',name='Axial',exact=True).tap()
    mobile.locator('#freeze').tap()
    assert mobile.locator('#freeze-dialog').is_visible()
    mobile.locator('#edit').tap()
    mobile.get_by_role('button',name='Oxblood').tap()
    mobile.get_by_role('button',name='Back to proof').tap()
    assert mobile.locator('#stage').evaluate('(el)=>el===document.activeElement && el.getBoundingClientRect().top>=0')
    report['mobile_width']=width
    report['flows'].append('Mobile touch rotation, scrolling, modal and reduced motion')
    assert not report['browser_errors']
    browser.close()
print(json.dumps(report, indent=2))
if args.capture:
    (evidence/'browser-final.json').write_text(json.dumps(report,indent=2)+'\n')
