import os
import base64,io,json,math
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright
import numpy as np
from PIL import Image
root=Path.cwd()
with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=next(root.glob('bridge*')))) as s,sync_playwright() as pw:
 Thread(target=s.serve_forever,daemon=True).start()
 b=pw.chromium.launch(executable_path=os.environ.get('REVIEW_CHROMIUM'),args=['--no-sandbox','--disable-dev-shm-usage'])
 p=b.new_page(accept_downloads=True);p.goto(f'http://127.0.0.1:{s.server_port}/')
 rows=[''.join('1' if 97<=x<=134 and 57<=y<=94 else '0' for x in range(216)) for y in range(144)]
 d=dict(format='bridgecut/1',w=216,h=144,cellMM=.5,id='custom',name='Diagonal',latin='',rows=rows,bridges=[dict(a=dict(x=96,y=56),b=dict(x=135,y=95),width=2)],width=2)
 p.locator('#designfile').set_input_files({'name':'probe.json','mimeType':'application/json','buffer':json.dumps(d).encode()})
 p.wait_for_function("document.querySelector('#name').textContent==='Diagonal'")
 with p.expect_download() as e:p.click('#export')
 svg=Path(e.value.path()).read_text()
 raw=p.evaluate("""async (svg)=>{const im=new Image();im.src='data:image/svg+xml,'+encodeURIComponent(svg);await im.decode();const c=document.createElement('canvas');c.width=216;c.height=144;let x=c.getContext('2d');x.fillStyle='white';x.fillRect(0,0,216,144);x.drawImage(im,0,0,216,144);return c.toDataURL().split(',')[1];}""",svg)
 mask=np.asarray(Image.open(io.BytesIO(base64.b64decode(raw))))[:,:,0]>127
 samples=[]
 for along in np.linspace(108.001,118.999,141):
  t=np.linspace(-6,6,12001); xx=np.floor(along+t/math.sqrt(2)).astype(int); yy=np.floor(along-40-t/math.sqrt(2)).astype(int)
  samples.append(float(mask[yy,xx].sum())*0.001*0.5)
 result={'angle':45,'commanded_mm':2,'interior_cross_sections':len(samples),'min_mm':min(samples),'max_mm':max(samples)}
 print(result);(root/'P10-diag.json').write_text(json.dumps(result));b.close()
