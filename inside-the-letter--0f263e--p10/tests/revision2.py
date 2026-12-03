"""Exact-content and print extent regression cases with real browser downloads."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
import json,sys,shutil,threading,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]);dest.mkdir(exist_ok=True,parents=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
def download(p,id,fn):
 with p.expect_download() as d:p.click('#'+id)
 target=dest/fn;d.value.save_as(target);return target
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
 p=b.new_context().new_page();p.goto(url);p.evaluate('document.fonts.ready')
 original='稿首\x0c第二页｜新段落';expected='稿首\n第二页｜新段落'
 p.fill('#poem',original);assert p.input_value('#poem')==expected
 p.click('#files');assert download(p,'read','normalized.txt').read_text()==expected
 saved=json.loads(download(p,'save','normalized.json').read_text());assert saved['text']==expected
 p.locator('dialog button[aria-label="关闭"]').click();p.reload();assert p.input_value('#poem')==expected
 p.locator('.subtitle-edit summary').click()
 for subtitle in ['TEAPOT','山水林间的信'*7,'RAIN·河流 '*9,'河'*80]:
  p.fill('#subtitle',subtitle)
  for downloaded in [False,True]:
   if downloaded:
    f=download(p,'export','proof.svg');new=p.context.new_page()
    new.route('**/proof.svg',lambda route:route.fulfill(content_type='image/svg+xml',body=f.read_bytes()));new.goto(url+'proof.svg')
   else:new=p
   new.evaluate('document.fonts.ready')
   box=new.locator('svg text').filter(has_text=subtitle).first.evaluate('(e)=>{const b=e.getBBox();return [b.x,b.x+b.width]}')
   assert 30<=box[0]<box[1]<=482,(subtitle,box)
   if downloaded:new.close()
  print('Subtitle',len(subtitle),box)
 m=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True);m.goto(url);m.tap('#shape');m.locator('#size').scroll_into_view_if_needed()
 m.fill('#poem','雨声。'*200);m.locator('#export').scroll_into_view_if_needed()
 assert '待排' in m.locator('#jump-paper').inner_text() and '剩余' in m.locator('#export-note').inner_text()
 y=m.evaluate('scrollY');m.tap('#jump-paper');assert m.locator('#paper').bounding_box()['y']<200
 m.tap('#jump-back');assert abs(m.evaluate('scrollY')-y)<12
 print('PDF page feed: visible, TXT, JSON, refresh, print metadata agree. Mobile status and live preview round trip.')
 r=ET.parse(dest/'proof.svg').getroot();assert r.find('{http://www.w3.org/2000/svg}desc').text==expected
 b.close()
server.shutdown()
