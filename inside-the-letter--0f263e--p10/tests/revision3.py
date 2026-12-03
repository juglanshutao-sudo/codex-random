"""Follow a segment across holes in both orders, then restore the printed plate as an editor document."""
import json, shutil, sys, threading
import xml.etree.ElementTree as ET
from functools import partial
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]);dest.mkdir(exist_ok=True,parents=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start()
URL=f'http://127.0.0.1:{server.server_port}/'
def load(p,filename,body):
 p.click('#files');p.locator('#file-input').set_input_files({'name':filename,'mimeType':'image/svg+xml' if filename.endswith('.svg') else 'application/json','buffer':body})
 p.wait_for_function('!document.querySelector("dialog").open')
def download(p,selector,file):
 with p.expect_download() as d:p.click(selector)
 d.value.save_as(file)
def rect(x,y,a,b):return [[x,y],[a,y],[a,b],[x,b]]
poem='水与木在窗里相逢，轻轻敲响玻璃。'+'沿火车的反光找回第二扇窗，窗沿停着归鸟。'*7+'\n檐下的 👩🏽‍🎨 写下 é，等一阵风吹开下一页。'
doc=dict(format='vessel-poem/1',title='双窗来信',subtitle='TWO WINDOWS',text=poem,polys=[rect(19,12,461,339),rect(138,13,202,198),rect(262,13,321,197)],size=13,leading=2,order='right')
with sync_playwright() as w:
 browser=w.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
 for mobile,width,height in [(False,1360,900),(True,390,844)]:
  context=browser.new_context(viewport={'width':width,'height':height},is_mobile=mobile,has_touch=mobile)
  p=context.new_page();p.goto(URL);p.evaluate('document.fonts.ready')
  def press(id):
   el=p.locator('#'+id);(el.tap if mobile else el.click)()
  load(p,'windows.json',json.dumps(doc,ensure_ascii=False).encode())
  press('reading');assert '接左边' in p.locator('#segment-next').inner_text()
  first=p.locator('text[data-run="0"] tspan').first.get_attribute('x')
  press('next');assert float(p.locator('text[data-run="1"] tspan').first.get_attribute('x'))<float(first)
  chosen=p.locator('#segment-text').inner_text();press('to-source')
  assert p.locator('#poem').evaluate('e=>e.value.slice(e.selectionStart,e.selectionEnd)')==chosen
  p.locator('text[data-run="0"] tspan').first.click();assert p.input_value('#segment')=='1'
  p.select_option('#order','left');assert '接右边' in p.locator('#segment-next').inner_text()
  press('next');p.evaluate('scrollTo(0,0)');p.locator('#notice').wait_for(state='hidden');p.screenshot(path=dest/('mobile-read.png' if mobile else 'desktop-read.png'),full_page=True)
  if not mobile:
   original={**doc,'order':'left'}
   file=dest/'two-windows.svg';download(p,'#export',file)
   ns='{http://www.w3.org/2000/svg}';svg=ET.parse(file).getroot();assert json.loads(svg.find(ns+'metadata[@id="vessel-project"]').text)==original
   assert svg.find(ns+'desc').text==poem and not any('data-run' in e.attrib for e in svg.iter())
   p.select_option('#preset','2');load(p,file.name,file.read_bytes())
   assert p.input_value('#poem')==poem and p.input_value('#title')=='双窗来信'
   p.click('#files');download(p,'#save',dest/'reopened.json');p.locator('dialog button[aria-label="关闭"]').click()
   assert json.loads((dest/'reopened.json').read_text())==original
   load(p,'flattened.svg',b'<svg xmlns="http://www.w3.org/2000/svg"><rect width="3" height="4"/></svg>')
   assert '没有内嵌工程' in p.locator('#notice').inner_text() and p.input_value('#poem')==poem
   print('Print→reopen→JSON equality, full manuscript and both holes; a flattened SVG leaves the work intact.')
  print(width,height,'both segment orders, same-band direction, click-to-trace, exact source selection checked')
  context.close()
 browser.close()
server.shutdown()
