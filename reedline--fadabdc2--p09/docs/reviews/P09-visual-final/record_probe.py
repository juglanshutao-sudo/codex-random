from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import json,sys
out=Path(__file__).parent
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=sys.argv[1])) as srv,sync_playwright() as pw:
 Thread(target=srv.serve_forever,daemon=True).start()
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 report={}
 for touch in (False,True):
  mode='touch' if touch else 'keyboard'
  ctx=b.new_context(viewport={'width':360 if touch else 1280,'height':640 if touch else 900},is_mobile=touch,has_touch=touch,accept_downloads=True)
  p=ctx.new_page();err=[];p.on('pageerror',lambda e:err.append(str(e)));p.goto('http://127.0.0.1:'+str(srv.server_port))
  def act(sel):
   t=p.locator(sel)
   if touch:t.tap()
   else:t.focus();p.keyboard.press('Enter')
  def stat(key):return p.locator('#'+key).text_content()
  def focus():return p.evaluate('document.activeElement.dataset.point || document.activeElement.id || document.activeElement.tagName')
  def board():return p.locator('#points button').evaluate_all("bs=>bs.map(b=>b.querySelector('.dark')?'B':b.querySelector('.light')?'I':'.').join('')")
  def threats():return p.locator('#points .threat').evaluate_all("bs=>bs.map(b=>b.dataset.point)")
  def save(name):
   with p.expect_download() as ds:act('#export')
   ds.value.save_as(str(out/name));return json.loads((out/name).read_text())
  def openfile(obj):
   with p.expect_file_chooser() as chooser:act('#open-record')
   chooser.value.set_files({'name':'review.json','mimeType':'application/json','buffer':json.dumps(obj).encode()})
  if touch:
   p.locator('#edition').select_option('crossing');act('[data-point=e3]')
  else:
   p.locator('[data-point=d3]').focus();p.keyboard.press('ArrowRight');p.keyboard.press('Space')
  boxes=[c.bounding_box() for c in p.locator('.move-choice').all()]
  assert all(x['y']>=0 and x['y']+x['height']<=p.viewport_size['height'] for x in boxes)
  assert threats()==['f3','g3']
  if not touch:
   p.keyboard.press('Tab');assert threats()==['c3']
   p.keyboard.press('Shift+Tab');assert threats()==['f3','g3']
   p.keyboard.press('Enter')
  else:act('[data-mode=W]')
  assert focus()=='e3'
  partial_board=board();part=save(mode+'-partial.json')
  assert part['turns'][0]['complete'] is False and len(part['turns'][0]['steps'])==1
  openfile(part);p.wait_for_function('document.querySelector("#record-status").textContent==="Verified 1 step."')
  act('#next');assert board()==partial_board and stat('action-title')=='Unfinished record'
  wrong=json.loads(json.dumps(part));wrong['turns'][0]['steps'][0]='a1-i5A'
  openfile(wrong);p.wait_for_function('document.querySelector("#record-status").textContent.includes("illegal step")')
  assert board()==partial_board and stat('stepcount')=='Step 1 / 1'
  act('#live');assert stat('action-title')=='Continue the relay' and board()==partial_board
  if touch:
   for pt in ('f4','f5','g5','g4'):act('[data-point='+pt+']')
  else:
   p.locator('[data-point=e3]').focus()
   for key in ('ArrowUp','ArrowLeft','Enter','ArrowUp','ArrowRight','Enter'):p.keyboard.press(key)
  assert stat('action-title')=='Study solved' and focus()=='action-title'
  final_board=board();rec=save(mode+'-solved.json')
  assert rec['turns'][0]['complete'] and len(rec['turns'][0]['steps'])==(5 if touch else 3)
  if touch:
   p.locator('#edition').select_option('fork');act('[data-point=e3]');act('[data-mode=W]')
  else:
   p.locator('#edition').select_option('full')
  original=board();oldtitle=stat('title');openfile(rec)
  p.wait_for_function('document.querySelector("#record-status").textContent.startsWith("Verified")')
  if touch:
   for _ in rec['turns'][0]['steps']:act('#next')
  else:
   p.locator('#timeline').focus();p.keyboard.press('End')
  assert board()==final_board and stat('action-title')=='Study solved'
  act('#live');assert oldtitle==stat('title') and original==board()
  assert not err
  report[mode]={'choiceBoxes':boxes,'partial':part,'verifiedSolved':rec,'restoredLiveTitle':oldtitle,'errors':err}
  ctx.close()
 b.close()
(out/'record-probe.json').write_text(json.dumps(report,indent=2)+'\n')
