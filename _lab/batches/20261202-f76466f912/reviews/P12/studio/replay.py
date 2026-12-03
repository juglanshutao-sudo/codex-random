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
 assert not errors,errors
 print('page errors',errors)
 browser.close()
