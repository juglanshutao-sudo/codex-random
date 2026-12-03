from pathlib import Path
from playwright.sync_api import sync_playwright
import argparse
args=argparse.ArgumentParser()
args.add_argument('output', type=Path)
out=args.parse_args().output
out.mkdir(exist_ok=True,parents=True)
root=Path(__file__).resolve().parents[4]
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)+'/_lab/batches/20261202-2a9598eba2c8/index.html'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 for label,width,height in [('desktop',1280,870),('mobile',390,844)]:
  page=b.new_page(viewport={'width':width,'height':height},has_touch=label=='mobile')
  page.goto(url);n=page.locator('article:visible').count()
  assert n==16
  assert page.locator('.featured img').evaluate_all('els=>els.every(el=>el.complete&&el.naturalWidth>0)')
  page.get_by_role('button',name='工程研究').click(); assert page.locator('article:visible').count()==4
  page.get_by_role('button',name='全部').click(); assert page.locator('article:visible').count()==n
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
  page.screenshot(path=str(out/(label+'.png'))); print(label,n,'items and 4 research entries; no horizontal overflow')
 b.close()
