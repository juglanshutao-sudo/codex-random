from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
s=ThreadingHTTPServer(('127.0.0.1',0),Quiet);Thread(target=s.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for w,h in [(320,640),(390,844),(360,740)]:
  page=b.new_page(viewport={'width':w,'height':h},has_touch=True,is_mobile=True)
  page.goto(f'http://127.0.0.1:{s.server_port}/')
  canvas=page.locator('#measured');r=canvas.bounding_box()
  canvas.tap(position={'x':r['width']*.35,'y':r['height']*.5})
  quick=page.locator('#quick');bar=page.locator('#fine')
  assert '(28, 20)' in quick.inner_text()
  base=page.evaluate('scrollY')
  for dn,target in [('右','(29, 20)'),('下','(29, 21)'),('左','(28, 21)'),('上','(28, 20)')]:
   btn=page.get_by_role('button',name=dn+'移一格');box=btn.bounding_box()
   assert min(box['width'],box['height'])>=44
   btn.tap();assert target in quick.inner_text() and page.evaluate('scrollY')==base
  print(w,h,'tap readout',quick.inner_text(),'feedbackY',quick.bounding_box()['y'],'scroll',base,'bar',bar.bounding_box())
  assert quick.bounding_box()['y']<h
  if w==320:page.screenshot(path='/tmp/replay-v3/phone320.png')
  page.locator('#hideFine').tap()
  page.locator('#mask').select_option('split')
  page.locator('#amp').fill('0')
  page.locator('#step').select_option('256')
  page.locator('#baseline').select_option('column')
  assert page.locator('#scanRate').inner_text()=='0.0%' and page.locator('#qualityRate').inner_text()=='0.0%'
  page.locator('#witnessPanel summary').tap();print('two shores',page.locator('#witnessDetail').inner_text())
  page.close()
 page=b.new_page(viewport={'width':1280,'height':900})
 page.goto(f'http://127.0.0.1:{s.server_port}/')
 c=page.locator('#measured');r=c.bounding_box();c.click(position={'x':(56.5/80)*r['width'],'y':(22.5/40)*r['height']})
 page.locator('#edgePanel summary').click();page.locator('#findFirst').click()
 print('edge',page.locator('#edgeDetail').inner_text())
 page.locator('#baseline').select_option('column')
 print('column rate',page.locator('#scanRate').inner_text(), 'quality rate',page.locator('#qualityRate').inner_text())
 page.close();b.close()
s.shutdown()
