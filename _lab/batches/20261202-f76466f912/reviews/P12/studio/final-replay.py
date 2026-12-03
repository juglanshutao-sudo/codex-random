"""Usage: python interaction.py PROJECT_DIR; offline browser loads files from that directory."""
from pathlib import Path
import json,sys,tempfile,math,xml.etree.ElementTree as ET
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve()
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 ctx=browser.new_context(viewport={'width':390,'height':844},accept_downloads=True,is_mobile=True,has_touch=True)
 def route(r):
  f=root/(urlsplit(r.request.url).path.lstrip('/') or 'index.html')
  if f.is_file():
   mime={'html':'text/html','mjs':'text/javascript','css':'text/css'}.get(f.suffix[1:],'text/plain')
   r.fulfill(body=f.read_bytes(),content_type=mime+'; charset=utf-8')
  else: r.fulfill(status=404,body='')
 ctx.route('http://test.local/**',route)
 page=ctx.new_page(); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://test.local/')
 page.locator('#tiles polygon').first.wait_for()
 with page.expect_download() as dl: page.locator('#export').tap()
 tree=ET.parse(dl.value.path()); ns='{http://www.w3.org/2000/svg}'
 polys={s.get('data-stone'):[tuple(map(float,p.split(','))) for p in s.get('points').split()] for s in tree.iter(ns+'polygon')}
 poly,nextpoly=polys['8-0.4000000'],polys['8-0.4333333']
 pair=min((math.dist(a,b),a,b) for a in poly for b in nextpoly)
 print('default exported',len(polys),'nominal',page.locator('#gapValue').inner_text(),'min vertex pair (distance upper bound)',pair)
 page.locator('[data-tool="stone"]').tap();page.locator('#canvas').focus()
 page.keyboard.press(']');page.locator('[data-color="6"]').tap()
 pre=int(page.locator('#total').inner_text());page.locator('#split').tap()
 assert int(page.locator('#total').inner_text())==pre+1
 page.reload();page.locator('#tiles polygon').first.wait_for()
 with page.expect_download() as dl: page.locator('#export').tap()
 p2=list(ET.parse(dl.value.path()).iter(ns+'polygon'));assert len(p2)==pre+1
 print('split/reload/export',pre,'->',len(p2),'child pigments',[s.get('fill') for s in p2[:2]])
 page.locator('#preset').select_option('2');print('return preset',page.locator('#warning').inner_text())
 page.locator('#undo').tap();assert int(page.locator('#total').inner_text())==pre+1

 old=json.loads((root/'examples/edited-river.json').read_text());old.pop('repair',None)
 page.evaluate("(d)=>localStorage.setItem('andamento-studio-v1',JSON.stringify(d))",old)
 page.reload();page.locator('#tiles polygon').first.wait_for()
 assert page.locator('#clearance').inner_text()=='0.174'
 def export(name):
  with page.expect_download() as dl:page.locator('#export').tap()
  data=dl.value.path().read_bytes()
  Path(tempfile.gettempdir(),'f764-studio-'+name+'.svg').write_bytes(data)
  return data
 before=export('before');page.locator('#locate').tap()
 print('legacy draft',page.locator('#detailTitle').inner_text(),page.locator('#detailText').inner_text())
 page.locator('#canvas').focus();page.keyboard.press(']')
 print('after locate + ]:',page.locator('#detailTitle').inner_text(),'material=',page.locator('#stoneLabel').inner_text(),'can split',page.locator('#split').is_enabled())
 page.locator('#repair').tap();assert page.locator('#clearance').inner_text()=='2.100'
 repaired=export('after');assert repaired!=before
 count=lambda d:sum(1 for q in ET.fromstring(d).iter(ns+'polygon') if q.get('data-stone'))
 assert count(before)==count(repaired)==271
 page.locator('#undo').tap();assert export('undone')==before
 page.locator('#repair').tap();page.reload();assert export('restored')==repaired
 print('target 2.1 u; exported 271→271; undo identical to original, reload identical to repaired')
 assert not errors,errors
 print('page errors',errors)
 browser.close()
