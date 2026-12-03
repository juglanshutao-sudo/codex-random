"""Exercise a fresh Chromium, including JSON round-trip and actual A4 printing."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse, json, os, shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
import fitz
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--evidence',type=Path,default=None)
opts=parser.parse_args()
with TemporaryDirectory(prefix='veneer-qa-') as tmp, sync_playwright() as pw:
 class Quiet(SimpleHTTPRequestHandler):
  def log_message(self,*args): pass
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
 Thread(target=server.serve_forever,daemon=True).start()
 url=f'http://127.0.0.1:{server.server_port}/index.html'
 out=opts.evidence or Path(tmp)
 out.mkdir(exist_ok=True,parents=True)
 browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
 ctx=browser.new_context(viewport={'width':1420,'height':960},accept_downloads=True)
 page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url);page.wait_for_function('document.querySelectorAll("#stage polygon").length===15');page.wait_for_timeout(300)
 page.screenshot(path=out/'desktop.png')
 assert page.locator('#audit').inner_text()=='通过'
 page.locator('#parts').select_option('F04');page.locator('[data-wood="cherry"]').click();page.locator('#grain').fill('63');page.locator('#mirror').click()
 assert page.locator('#degrees').inner_text()=='117°' and '逆时针深偏右' in page.locator('#boardcaption').inner_text()
 page.locator('#calTab').click();page.locator('#inlayT').fill('1.2');page.locator('#inlayT').press('Tab')
 page.locator('#plane').select_option('normal');page.locator('#kerf').fill('.26');page.locator('#kerf').press('Tab');page.locator('#angle').fill('12.5');page.locator('#angle').press('Tab')
 expected=.26/__import__('math').cos(__import__('math').radians(12.5))-1.2*__import__('math').tan(__import__('math').radians(12.5))
 assert page.locator('#gap').inner_text()==f'{expected:+.3f} mm'
 page.locator('#observation').fill('.008');page.locator('#observation').press('Tab')
 page.screenshot(path=out/'calibration.png')
 with page.expect_download() as download:page.locator('#save').click()
 saved=Path(tmp)/'roundtrip.json';download.value.save_as(saved)
 project=json.loads(saved.read_text());assert project['back'] and project['regions'][3]['grain']==63 and project['cal']['observation']==.008
 page.reload();page.locator('#parts').select_option('F04');assert page.locator('#degrees').inner_text()=='117°'
 page.locator('#file').set_input_files(saved);page.wait_for_function("document.querySelector('#status').textContent.includes('已打开')")
 assert page.evaluate("JSON.parse(localStorage.getItem('veneer-pairs.b2cf.v1'))")==project
 page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
 page.wait_for_function("document.querySelector('#status').textContent.includes('打开失败')")
 assert page.evaluate("JSON.parse(localStorage.getItem('veneer-pairs.b2cf.v1'))")==project
 for stock in ('060','120'):
  page.locator('#file').set_input_files(ROOT/'examples'/f'feather-spaced-{stock}.veneer.json')
  page.wait_for_function("document.querySelector('#status').textContent.includes('已打开')")
  page.locator('#output').click()
  with page.expect_download() as download:page.locator('#exportHtml').click()
  sheet=Path(tmp)/f'{stock}.html';download.value.save_as(sheet);page.locator('dialog .close').click()
  pp=ctx.new_page();pp.set_content(sheet.read_text(),wait_until='load');assert pp.locator('section').count()==4
  assert pp.locator('section').nth(0).locator('[data-edge] polygon').evaluate_all('(els)=>els.map(e=>e.getAttribute("points"))')==pp.locator('section').nth(1).locator('[data-edge] polygon').evaluate_all('(els)=>els.map(e=>e.getAttribute("points"))')
  pdf=out/f'feather-{stock}-A4.pdf';pp.pdf(path=pdf,prefer_css_page_size=True,print_background=True)
  doc=fitz.open(pdf);assert len(doc)==4;assert abs(doc[0].rect.width-210*72/25.4)<1
  # Confirm the actual printed PDF line between the two scale-bar ticks is 50 mm.
  lengths=[abs(item[1].x-item[2].x)*25.4/72 for path in doc[0].get_drawings() for item in path['items'] if item[0]=='l' and abs(item[1].y-item[2].y)<.01]
  assert min(abs(length-50) for length in lengths)<.03
  print(f'feather-{stock}: 4 A4 pages; 15 shared paths; bar {min(lengths,key=lambda x:abs(x-50)):.3f} mm')
  doc.close();pp.close()
 page.locator('#blank').click();page.locator('#apply').click();page.locator('#draw').click()
 for x,y in [(20,20),(65,20),(43,56)]:
  point=page.locator('#stage').evaluate('(svg,[x,y])=>{let p=new DOMPoint(x,y).matrixTransform(svg.getScreenCTM());return [p.x,p.y]}',[x,y])
  page.mouse.click(*point)
 page.locator('#finish').click();assert page.locator('#partcode').inner_text()=='F01'
 page.locator('#points').click();page.locator('#partname').fill('自作三角');page.locator('#coords').fill('3,3\n30,30\n3,30\n30,3');page.locator('#apply').click();assert '自交' in page.locator('#dialogError').inner_text()
 page.locator('#coords').fill('3,3\n30,3\n30,30');page.locator('#apply').click()
 assert '自作三角' in page.locator('#parts').inner_text()
 page.locator('#calTab').click();page.locator('#stack').select_option('insert');page.locator('#slope').select_option('in');assert page.locator('#depth').inner_text()=='0.80 mm'
 page.locator('#flush').select_option('front');assert page.locator('#depth').inner_text()=='0.60 mm'
 phone=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
 mob=phone.new_page();mob.goto(url);mob.wait_for_timeout(300);assert mob.evaluate('document.documentElement.scrollWidth<=innerWidth')
 mob.screenshot(path=out/'mobile.png',full_page=True)
 mob.locator('#parts').select_option('F03');mob.locator('#rotate').click();assert mob.locator('#degrees').inner_text()=='53°'
 assert not errors,errors
 print('PASS desktop edit, reflected grain and handedness, file save/reopen, reload, reject invalid file, coupon observation, drawing and self-crossing rejection, layer/face swap, phone rotate and width.')
 browser.close();server.shutdown();server.server_close()
