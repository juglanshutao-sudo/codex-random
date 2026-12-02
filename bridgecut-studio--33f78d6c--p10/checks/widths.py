"""Measure physical width in downloaded SVGs across a rectangular opening."""
import base64
import io
import json
import math
import os
import sys
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import quote
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'evidence'/'v2-widths.json'
W,H=216,144
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
def load_fixture(page, folder):
    raw = {'format':'bridgecut/1','w':W,'h':H,'cellMM':.5,'id':'custom',
           'name':'截面检定','latin':'Cross section','width':2.5,'bridges':[],
           'rows':[''.join('1' if 35<=x<181 and 25<=y<119 else '0' for x in range(W)) for y in range(H)]}
    path=folder/'width-fixture.json'
    path.write_text(json.dumps(raw))
    page.locator('#designfile').set_input_files(path)
    page.wait_for_function("document.querySelector('#name').textContent==='截面检定'&&document.querySelector('#bridgeCount').textContent==='0'")
def put_bridge(page,a,b):
    page.locator('[data-tool=bridge]').click()
    art=page.locator('#art')
    box=art.bounding_box()
    for x,y in [a,b]:
        art.click(position={'x':(x+.5)*box['width']/W,'y':(y+.5)*box['height']/H})
def export_mask(page):
    with page.expect_download() as pending:page.locator('#export').click()
    svg=pending.value.path().read_text()
    doc=ET.fromstring(svg)
    assert doc.attrib['width']=='108mm' and doc.attrib['height']=='72mm'
    url='data:image/svg+xml,'+quote(svg)
    encoded=page.evaluate("""async url=>{
        const im=new Image();im.src=url;await im.decode();const c=document.createElement('canvas');
        c.width=216;c.height=144;const x=c.getContext('2d');x.fillStyle='white';x.fillRect(0,0,216,144);
        x.drawImage(im,0,0,216,144);return c.toDataURL().split(',')[1];
    }""",url)
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(encoded))).convert('L'))>127
def diagonal_widths(paper):
    # At x=y+36, sweep normal cross-sections over 12 mm near the middle.
    widths=[]
    for phase in np.arange(0,24,.1):
        x,y=96.5+phase,60.5+phase
        t=np.arange(-10,10,.002)
        ix=np.floor(x-t/math.sqrt(2)).astype(int)
        iy=np.floor(y+t/math.sqrt(2)).astype(int)
        widths.append(np.count_nonzero(paper[iy,ix])*.002*.5)
    return [round(min(widths),3),round(max(widths),3)]
cases=[('horizontal',(25,72),(190,72)),('vertical',(108,17),(108,126)),('diagonal45',(53,17),(163,127))]
with ThreadingHTTPServer(('127.0.0.1',31711),partial(Handler,directory=str(ROOT))) as server, tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    result={};bad=[]
    for direction,a,b in cases:
        entries=[]
        for n in range(2,13):
            p=browser.new_page(viewport={'width':1300,'height':850},accept_downloads=True)
            p.goto('http://127.0.0.1:31711/')
            load_fixture(p,Path(td));put_bridge(p,a,b)
            value=n/2;p.locator('#width').fill(f'{value:g}')
            paper=export_mask(p)
            p.close()
            if direction=='diagonal45':
                measured=diagonal_widths(paper)
                if max(abs(x-value) for x in measured)>.71:bad.append([direction,value,measured])
            else:
                measured=float((paper[25:119,108] if direction=='horizontal' else paper[72,35:181]).sum()*.5)
                if measured!=value:bad.append([direction,value,measured])
            entries.append({'nominalMM':value,'measuredMM':measured})
        result[direction]=entries
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps({'chromium':browser.version,'samples':result,'outOfTolerance':bad},indent=2)+'\n')
    print('SVG sections:',33,'outside tolerance:',bad)
    browser.close()
    if bad:sys.exit(1)
