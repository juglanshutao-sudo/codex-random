"""Measure wet ink in sheet pixels, including the published V1 counterexample."""
import argparse,json,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
args=argparse.ArgumentParser();args.add_argument('--native',action='store_true');opt=args.parse_args()
root=Path(__file__).resolve().parents[1]
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)));threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage']);pg=b.new_page();pg.goto(url);pg.locator('#tryTab').click()
 s={'version':1,'dots':[[.72,.65]],'pressure':75,'angle':0,'seed':12345,'phase':'open'}
 if opt.native:s.update(version=2,dots=[[.22,.36],[.33,.67]])
 pg.locator('#load').set_input_files({'name':'old.json','mimeType':'application/json','buffer':json.dumps(s).encode()})
 rows=[]
 for angle in [0,12,-12,0]:
  pg.locator('#angle').fill(str(angle));rows.append([angle,pg.locator('#sheet').evaluate('''e=>{const a=e.getContext('2d').getImageData(0,0,e.width,e.height).data;let n=0,x=0,y=0;for(let k=0;k<a.length;k+=4){if(a[k]<135){const i=k/4;n++;x+=i%e.width;y+=Math.floor(i/e.width)}}return [x/n,y/n,n]}''')])
 print(json.dumps(rows));b.close()
