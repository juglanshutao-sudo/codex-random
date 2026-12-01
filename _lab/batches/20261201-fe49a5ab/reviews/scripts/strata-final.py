from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
import json, xml.etree.ElementTree as ET
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(Path.cwd())))
Thread(target=s.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{s.server_port}/'
with sync_playwright() as pw, TemporaryDirectory() as tmp:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    print('Chromium',b.version)
    p=b.new_page(viewport={'width':1280,'height':800}); errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
    p.goto(url);p.get_by_role('button',name='Fault',exact=True).click()
    p.locator('#direction').select_option('-1');p.locator('#position').fill('80')
    p.locator('#earlier').click();p.get_by_role('button',name='Done').click()
    assert p.locator('.event-name').all_text_contents()[-2]=='Upthrow fault'
    with p.expect_download() as r:p.locator('#save').click()
    recipe=Path(tmp)/'recipe.json';r.value.save_as(recipe); content=json.loads(recipe.read_text()); assert content['events'][6]['position']==80
    p.locator('#shuffle').click();p.locator('#file').set_input_files(recipe);p.wait_for_function("document.querySelector('#seed').value==='417'")
    p.locator('#frame').fill('3')
    with p.expect_download() as r:p.locator('#export').click()
    svg=Path(tmp)/'export.svg'; r.value.save_as(svg); root=ET.parse(svg).getroot(); assert ('after 3 events' in root.attrib['aria-label']) and root.attrib['viewBox']=='0 0 960 502'
    print('saved, re-imported eight events, shifted edited upthrow to row 7, step 3 SVG',svg.stat().st_size,'bytes')
    p.reload(); assert p.locator('#frame').input_value()=='3'
    p.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"events":0}'})
    p.wait_for_selector('#status.error');assert p.locator('#frame').input_value()=='3'
    p.locator('#play').click();p.locator('#seed').fill('89123')
    p.wait_for_timeout(1250)
    assert p.locator('#seed').input_value()=='89123' and p.locator('#apply').is_visible()
    p.locator('#apply').click()
    assert p.locator('#seed').input_value()=='89123'
    with p.expect_download() as r:p.locator('#save').click()
    changed=Path(tmp)/'edited.json';r.value.save_as(changed); edited=json.loads(changed.read_text())
    assert edited['seed']==89123 and edited['events']==content['events']
    print('seed draft stayed 89123 over a 1250ms replay interval and applied; eight edited events retained')
    corrupt=dict(edited, seed=54321,events=[dict(edited['events'][0], material=['shale'])])
    p.locator('#file').set_input_files({'name':'material-array.json','mimeType':'application/json','buffer':json.dumps(corrupt).encode()})
    p.wait_for_selector('#status.error')
    assert p.locator('#seed').input_value()=='89123' and p.locator('#events li').count()==8
    print('array-valued material rejected; seed and eight-event work retained:',p.locator('#status').inner_text())
    mobile=b.new_page(viewport={'width':320,'height':640},is_mobile=True,has_touch=True);mobile.goto(url)
    mobile.get_by_role('button',name='Erode',exact=True).tap()
    mobile.locator('#amount').fill('75');mobile.get_by_role('button',name='Done').tap();assert mobile.locator('#events li').count()==8
    print('320px width/page',mobile.evaluate('document.documentElement.scrollWidth'),mobile.evaluate('innerWidth'),'errors',errors)
    mobile.locator('#inspect').tap()
    mobile.locator('#double').tap(); assert mobile.locator('#zoomvalue').inner_text()=='200%'
    mobile.locator('#magnified').evaluate('(im)=>im.decode()')
    detail=mobile.locator('#viewscroll').evaluate("""el=>{el.scrollLeft=500;el.scrollTop=250;return [el.scrollLeft,el.scrollTop,el.scrollWidth,el.clientWidth]}""")
    assert detail[0]==500 and detail[1]>0 and detail[2]>detail[3]
    mobile.locator('#fit').tap(); assert mobile.locator('#viewscroll').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
    mobile.locator('#viewclose').tap();assert not mobile.locator('#viewer').is_visible()
    print('320px inspector, pan x/y, scroll width, viewport width',detail,'fit restored')
    assert not errors
    b.close()

