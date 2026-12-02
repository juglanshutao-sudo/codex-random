"""Independent release-candidate probe; run from this project's directory."""
import json, os, shutil, sys, tempfile, threading
from contextlib import contextmanager
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

@contextmanager
def session():
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=Path.cwd()))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        url = f'http://127.0.0.1:{server.server_port}/index.html'
        p = browser.new_page(accept_downloads=True)
        p.goto(url)
        p.set_default_timeout(6000)
        try:
            yield p, Path(work), url, browser
        finally:
            browser.close()
            server.shutdown()

def save(p, button, destination):
    with p.expect_download() as download:
        p.click(button)
    download.value.save_as(destination)

def upload(p, selector, data):
    p.locator(selector).set_input_files({'name':'material.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
import re
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
colors=['#fffdf6','#193f44','#ec593c','#dfb754','#608e83']

def simulate(svg,g,lateral):
    # One ray per source-cell center. Normalize its direction, intersect the wall
    # in mm along the ray, reflect about the normal and hit the z=0 sheet.
    row,col=np.indices((40,60))
    r,e,d=g['radius'],g['eye'],g['distance']
    o=np.array([lateral,-d,e])
    pitch=1.6*r/60
    target=np.stack([(col+.5-30)*pitch,np.full_like(col,-r,dtype=float),(.22*r+(40-row-.5)*pitch)],axis=-1)
    v=target-o;v/=np.linalg.norm(v,axis=2,keepdims=True)
    proj=(v[:,:,:2]*o[:2]).sum(axis=2)
    aa=(v[:,:,:2]**2).sum(axis=2)
    discriminant=proj*proj-aa*(o[:2]@o[:2]-r*r)
    t=(-proj-np.sqrt(np.maximum(0,discriminant)))/aa
    m=o+t[:,:,None]*v
    valid=(discriminant>0)&(m[:,:,2]>0)&(m[:,:,2]<=g['height'])&(v[:,:,2]<0)
    n=m.copy();n[:,:,2]=0;n/=r
    reflected=v-2*(v*n).sum(axis=2,keepdims=True)*n
    p=m-(m[:,:,2]/reflected[:,:,2])[:,:,None]*reflected
    x=105+p[:,:,0];y=109-p[:,:,1]
    valid&=(x>=7)&(x<=203)&(y>=37)&(y<=241)
    expected=np.zeros((40,60),int)
    for path in ET.parse(svg).find(".//*[@id='paper-ink']"):
        color=colors.index(path.get('fill'))
        for raw in path.get('d').split('Z')[:-1]:
            pts=np.array(list(map(float,re.findall(r'[-\d.]+',raw)))).reshape(4,2)
            # Convex quad: all four oriented half-plane tests have the same sign.
            cross=np.stack([(b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]) for a,b in zip(pts,np.roll(pts,-1,axis=0))])
            inside=(cross.min(axis=0)>=0)|(cross.max(axis=0)<=0)
            expected[inside&valid]=color
    return expected

with session() as (p,d,_,__):
    doc=json.loads(Path('evidence/v1/coast-mail.json').read_text())
    doc['geometry']['eye']=170.05;doc['signature']='review <A> & B'
    upload(p,'#open',doc);p.wait_for_function("document.querySelector('#message').textContent.includes('已打开')")
    print('fraction',p.input_value('#eye'),'stepMismatch',p.locator('#eye').evaluate('e=>e.validity.stepMismatch'),'save',p.is_enabled('#save'),'export',p.is_enabled('#export'))
    if '--baseline' in sys.argv:
        assert p.locator('#eye').evaluate('e=>e.validity.stepMismatch') and p.is_disabled('#save') and p.is_disabled('#export')
        raise SystemExit
    assert p.is_enabled('#save') and p.is_enabled('#export')
    save(p,'#save',d/'project.json');assert json.loads((d/'project.json').read_text())==doc
    save(p,'#export',d/'paper.svg');p.click('#proofTab')
    palette=np.array([[int(c[k:k+2],16) for k in (1,3,5)] for c in colors])
    for x in (0,-30,17,30):
        p.locator('#sideEye').fill(str(x))
        save(p,'#saveProof',d/'eye.png')
        pix=np.asarray(Image.open(d/'eye.png').convert('RGB'))[5::10,5::10]
        truth=simulate(d/'paper.svg',doc['geometry'],x)
        mismatches=np.any(pix!=palette[truth],axis=2)
        print('eye',x,'oracle mismatches',mismatches.sum(),'changed source cells',(truth!=np.reshape(doc['pixels'],(40,60))).sum(),'ink',np.count_nonzero(truth))
        assert not mismatches.any()
    p.click('#centerEye');assert p.input_value('#sideEye')=='0'
    save(p,'#export',d/'second.svg');assert (d/'paper.svg').read_bytes()==(d/'second.svg').read_bytes()
