"""Fold actual rasterized PDF pages, measure route joins, then operate released files offline."""
import hashlib
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
from pathlib import Path
import fitz
import numpy as np
from PIL import Image
from playwright.sync_api import Error, sync_playwright

HERE=Path(__file__).resolve().parent
P=HERE.parents[4]/'crease-choir--ad33--p12'
names=[['六码头','回声湾'],['榆板桥','柳影渡'],['白垩埠','晾网埠']]
scale=12
mm=72/25.4
def raster(page):
    pix=page.get_pixmap(matrix=fitz.Matrix(scale/mm,scale/mm))
    return Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
def extrapolate(view,seam,side):
    # Fit centreline to each occupied dash column near join, retaining only the route's red.
    im=np.asarray(view)
    xs=[]; ys=[]; thickness=[]
    for dx in range(1,28):
        x=seam*scale+side*dx
        col=im[21*scale:58*scale,x].astype(float)
        red=np.linalg.norm(col-np.array([170,67,39]),axis=1)<45
        yy=np.where(red)[0]
        if len(yy):
            xs.append(side*dx/scale);ys.append(np.median(yy)/scale);thickness.append(len(yy)/scale)
    if len(xs)<3:raise ValueError((seam,side,xs))
    return np.polyfit(xs,ys,1)[1],np.median(thickness)
def joins(view):
    records=[]
    for seam in (70,140):
        left,lw=extrapolate(view,seam,-1)
        right,rw=extrapolate(view,seam,1)
        records.append({'x_mm':seam,'centreline_step_mm':round(abs(right-left),3),'median_ink_width_mm':round((lw+rw)/2,3)})
    return records
with fitz.open(P/'river-book.pdf') as pdf:
    front,back=map(raster,pdf)
    open_gates=front.crop((0,149*scale,210*scale,223*scale))
    closed=back.crop((0,223*scale,210*scale,297*scale)).rotate(180)
    folded={}
    for mode in range(8):
        bits=f'{mode:03b}'
        view=open_gates.copy()
        for i,c in enumerate(bits):
            if c=='0':
                x=i*70*scale
                view.paste(closed.crop((x,0,x+70*scale,74*scale)),(x,0))
        folded[bits]=hashlib.sha256(view.tobytes()).hexdigest()
    ideal=open_gates.copy()
    middle=closed.crop((70*scale,0,140*scale,74*scale))
    ideal.paste(middle,(70*scale,0))
    displaced=open_gates.copy()
    displaced.paste(middle,(70*scale,3*scale))
    pair=Image.new('RGB',(2*80*scale,32*scale))
    for i,frame in enumerate((ideal,displaced)):
        pair.paste(frame.crop((30*scale,25*scale,110*scale,57*scale)),(i*80*scale,0))
    pair.resize((1000,200),Image.Resampling.LANCZOS).save(HERE/'p12-join-ideal-offset.png')
    report={'page_mm':[[round(p.rect.width/mm,3),round(p.rect.height/mm,3)] for p in pdf],'distinct_folded_images':len(set(folded.values())),'state_101':{'nominal':joins(ideal),'2mm_duplex_plus_0.5mm_crease':joins(displaced)}}
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    pg=browser.new_page(viewport={'width':320,'height':680},reduced_motion='reduce')
    req=[];pg.on('request', lambda request:req.append(request.url))
    try:
        pg.goto((P/'index.html').as_uri()+'#000')
        mode='file'
    except Error as err:
        if 'ERR_BLOCKED_BY_ADMINISTRATOR' not in str(err): raise
        report['direct_file_result']='ERR_BLOCKED_BY_ADMINISTRATOR'
        pg.close()
        pg=browser.new_page(viewport={'width':320,'height':680},reduced_motion='reduce')
        pg.on('request', lambda request:req.append(request.url))
        local=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(P)))
        Thread(target=local.serve_forever,daemon=True).start()
        pg.goto(f'http://127.0.0.1:{local.server_port}/index.html#000')
        mode='loopback HTTP'

    pg.wait_for_selector('.gate')
    states=[]
    for next_state in ('000','001','011','010','110','111','101','100','000'):
        before=pg.locator('#bits').inner_text()
        if before!=next_state:
            i=next(j for j in range(3) if before[j]!=next_state[j]); b=pg.locator('.gate').nth(i)
            b.focus();pg.keyboard.press('Space')
        pg.wait_for_function('v=>document.querySelector("#bits").textContent===v',arg=next_state)
        a=pg.locator('.gate strong').all_text_contents()
        assert a==[names[j][int(n)] for j,n in enumerate(next_state)]
        text=pg.locator('#route').inner_text()
        states.append({'bits':next_state,'place':a,'text':text,'view_width':pg.evaluate('document.documentElement.scrollWidth')})
    pg.go_back();pg.wait_for_function('document.querySelector("#bits").textContent==="100"')
    pg.reload();kept=pg.locator('#bits').inner_text()
    pg.locator('summary').click()
    quotes=pg.locator('blockquote').all_inner_texts()
    pg.locator('footer a').click();pg.locator('li a').last.click()
    assert pg.locator('#bits').inner_text()=='111'
    with pg.expect_download() as event:pg.locator('header a').click()
    downloaded=Path(event.value.path()).read_bytes()==(P/'river-book.pdf').read_bytes()
    report.update({'browser':{'start_protocol':mode,'keyboard_cycle':states,'back_and_reload':kept,'three_quotes':quotes,'catalogue_last_link':pg.locator('#bits').inner_text(),'download_bytes_equal':downloaded,'external_urls':[v for v in req if not v.startswith(('file:','http://127.0.0.1:'))]}})
    browser.close()
print(json.dumps(report,indent=2,ensure_ascii=False))
