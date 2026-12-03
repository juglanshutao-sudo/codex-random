"""Reopen the delivered PDF. Derive outlines and ink positions from the print paths."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlparse
import re
import sys
from itertools import product
import fitz
def contains(vertices,px,py):
    winding=0
    for (x0,y0),(x1,y1) in zip(vertices,vertices[1:]+vertices[:1]):
        cross=(x1-x0)*(py-y0)-(px-x0)*(y1-y0)
        if y0 <= py < y1 and cross>0:winding+=1
        if y1 <= py < y0 and cross<0:winding-=1
    return winding!=0
from playwright.sync_api import sync_playwright

root=Path(sys.argv[1]).resolve()
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0), partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/index.html"
mm=25.4/72
phrases=['我举着左手','右手还暖着','请明早来领']
with sync_playwright() as p, TemporaryDirectory() as temp:
    b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-crashpad-for-testing','--disable-gpu','--disable-dev-shm-usage','--no-zygote','--single-process'])
    pg=b.new_page(viewport={'width':360,'height':740},has_touch=True)
    pg.goto(url)
    for i,text in enumerate(phrases):
        pg.locator('#ports button').nth(i).tap()
        assert text in pg.locator('#view').get_attribute('aria-label')
        shift=[]
        for k in ['Home','End']:
            pg.locator('#eye').focus();pg.keyboard.press(k)
            shift.append(pg.locator('#draw use').evaluate_all("(xs)=>xs.map(el=>el.transform.baseVal.consolidate().matrix.e)"))
        assert abs(shift[0][-1]-shift[1][-1])<.001
        assert abs(shift[0][0]-shift[1][0]-(-6*40/82))<.001
        pg.locator('#mode').tap()
        assert pg.locator('#draw polygon').count()==20
        pg.locator('#mode').tap()
        assert text in pg.locator('#view').get_attribute('aria-label') and '3 mm'==pg.locator('#offset').inner_text()
    print('3 windows at 360px, both parallax limits (front stationary; back displacement 2.927 mm), side / return, active channel / eye position passed.')
    pg.locator('#cal summary').tap()
    web={}
    for i in range(3):
        pg.locator('#ports button').nth(i).tap()
        for g,dx in [(8,0),(8,8),(7.5,-3),(9,10)]:
            pg.locator('#gap').fill(str(g));pg.locator('#drift').fill(str(dx))
            msg=pg.locator('#reading').inner_text()
            result=re.search(r'(\d+)/85.*?(\d+)/170',msg)
            assert result is not None,msg
            web[i,g,dx]=tuple(map(int,result.groups()))
    pg.locator('#resetCal').tap()
    assert pg.locator('#drift').input_value()=='0' and pg.locator('#gap').input_value()=='8'
    with pg.expect_download() as dl: pg.get_by_role('link').tap()
    out=Path(temp)/'book.pdf';dl.value.save_as(out)
    pg.reload()
    assert '送站的人'==pg.locator('#title').inner_text()
    print('Reopen resets to the first window. Chromium '+b.version)
    b.close()
    doc=fitz.open(out);assert len(doc)==7
    for page in doc:assert abs(page.rect.width*mm-210)<.3 and abs(page.rect.height*mm-297)<.3
    shells=[]
    for page in list(doc)[1:4]:
        for d in page.get_drawings():
            rect=d['rect']
            if d['type']!='s' or abs(rect.width*mm-180)>.2 or abs(rect.height*mm-88)>.2:continue
            lines=[i for i in d['items'] if i[0]=='l'];sub=[]
            while lines:
                chain=[lines.pop(0)[1:]]
                while lines and lines[0][1]==chain[-1][1]:chain.append(lines.pop(0)[1:])
                vertices=[((v.x-rect.x0)*mm,(v.y-rect.y0)*mm) for v,w in chain]
                if len(vertices)>2:sub.append(vertices)
            shells.append(sub)
    assert [len(x) for x in shells]==[3]*5+[0]
    bounds=[]
    for phrase in phrases:
        spans=doc[3].search_for(phrase);assert len(spans)==1
        s=spans[0];bounds.append((s.x0*mm-15,s.y0*mm-170,s.x1*mm-15,s.y1*mm-170))
    tested=0
    for src,cx in enumerate([34,90,146]):
        for dx,dy,gap in product([-3,0,3],[-2,0,2],[7.5,8,8.5]):
            eye=(cx+dx,43+dy)
            for target,(x0,y0,x1,y1) in enumerate(bounds):
                for u,v in product([0,.25,.5,.75,1],[0,.5,1]):
                    X=x0+(x1-x0)*u;Y=y0+(y1-y0)*v
                    through=True
                    for depth,holes in enumerate(shells[:5]):
                        f=(42+gap*depth)/(42+5*gap)
                        pt=(eye[0]+f*(X-eye[0]),eye[1]+f*(Y-eye[1]))
                        if not contains(holes[src],*pt):
                            through=False;break
                    assert through==(src==target),(src,target,dx,dy,gap,u,v)
                    tested+=1
    print(f'{tested} rays from actual PDF text bounds through five PDF cut layers: own word samples clear; cross-window samples blocked.')
    def ruling_length(page,target):
        lengths=[abs(i[2].x-i[1].x)*mm for d in page.get_drawings() for i in d['items'] if i[0]=='l' and abs(i[2].y-i[1].y)<.001]
        return min(lengths,key=lambda n:abs(n-target))
    ruler=ruling_length(doc[0],50);full=ruling_length(doc[4],180)
    assert abs(ruler-50)<.15 and abs(full-180)<.2
    print(f'Seven A4 pages; six 180 x 88 mm panels, 15 cutouts; {ruler:.3f} mm calibration, {full:.3f} mm assembly template. Physical paper untested.')

    # Independent winding-number tests on the actual printed outlines.
    for (i,g,dx),read in web.items():
        cx=[34,90,146][i]
        counts=[]
        for target in [34,90,146]:
            count=0
            for x,y in product(range(target+1,target+18),range(52,57)):
                for j,holes in enumerate(shells[:5]):
                    f=(42+j*g)/(42+5*g)
                    u=cx+(x-cx)*f-(dx if j==3 else 0)
                    v=43+(y-43)*f
                    if not any(contains(h,u,v) for h in (holes if j else [holes[i]])):break
                else:count+=1
            counts.append(count)
        assert read==(counts[i],sum(counts)-counts[i]),(i,g,dx,read,counts)
    print('12 aperture/gap/drift readings match six-sheet PDF winding counts; right channel standard, +8 mm, reset:',web[2,8,0],web[2,8,8],web[2,8,0])
    pg7=doc[6]
    paths=[]
    for d in pg7.get_drawings():
        r=d['rect']
        if d['type']=='s' and all(j[0]=='l' for j in d['items']) and (len(d['items'])==8 and abs(r.width*mm-34)<.1 or len(d['items'])==32 and abs(r.width*mm-50)<.1):
            xbase=12 if len(d['items'])==8 else 76
            paths.append([(j[1].x*mm-xbase+117,j[1].y*mm-43) for j in d['items']])
    assert len(paths)==2
    for delta in [0,8,0]:
        count=0
        for x,y in product(range(147,164),range(52,57)):
            if all(contains(h,146+(x-146)*(42+z)/82-(delta if z else 0),43+(y-43)*(42+z)/82) for h,z in zip(paths,[0,24])):count+=1
        assert count==web[2,8,delta][0]
        print('Page 7 two cut paths + back card: drift',delta,'mm; clear',count,'of 85.')
