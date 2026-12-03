"""Ray-bundle, page size and core interaction checks. See README for scope."""
import sys, shutil, tempfile, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from itertools import product
from pathlib import Path
from io import BytesIO
import fitz
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
from optics import *
P=Path(__file__).resolve().parent
E=P/'evidence'
def scan():
    cases=0
    # Grid of possible eye positions, plus systematic layer spacing errors.
    for px,targetidx in enumerate(CENTRES):
        for ex,ey,gap,tx,ty in product((-3,0,3),(-2,0,2),(7.5,8,8.5),(-.5,0,.5),(-.5,0,.5)):
            eye=(targetidx+ex,43+ey)
            for lab,xc in enumerate(CENTRES):
                for bx,by in product(range(1,18),range(52,57)):
                    world=(xc+bx,by)
                    passes=True
                    for i in range(5):
                        t=(DISTANCE+gap*i)/(DISTANCE+gap*5)
                        q=tuple(a+(b-a)*t for a,b in zip(eye,world))
                        q=(q[0]-(tx if i else 0),q[1]-(ty if i else 0))
                        if not within(q,silhouette(targetidx,i)):
                            passes=False; break
                    if passes != (px==lab):
                        raise AssertionError((px,lab,ex,ey,gap,tx,ty,bx,by,passes))
                    cases+=1
    print(f'{cases} ray cases, three channels, predicted 100% own-text samples clear and 0% cross-channel samples clear')
def geometry():
    for i in range(5):
        holes=[silhouette(x,i) for x in CENTRES]; spans=[(min(x for x,y in h),max(x for x,y in h)) for h in holes]
        bridges=[b[0]-a[1] for a,b in zip(spans,spans[1:])]
        assert min(bridges)>=4
        # Raster 0.125 mm. Flood fill from frame; any other solid is a loose island.
        scale=8; img=Image.new('L',(180*scale+1,88*scale+1),255);draw=ImageDraw.Draw(img)
        for h in holes:draw.polygon([(x*scale,y*scale) for x,y in h],fill=0)
        ImageDraw.floodfill(img,(1,1),100); assert img.getextrema()[1] < 255
        print('layer',i+1,'vertical webs (conservative bounding-box gap)',bridges,'mm; connected')
def pdf():
    with fitz.open(P/'print-at-100.pdf') as doc:
        assert len(doc)==7
        thumbs=[]
        for pg in doc:
            assert abs(pg.rect.width*25.4/72-210)<.3 and abs(pg.rect.height*25.4/72-297)<.3
            for w in pg.get_text('words'):
                assert -.2<w[0]<w[2]<pg.rect.width+.2,(pg.number,w)
            pix=pg.get_pixmap(matrix=fitz.Matrix(.52,.52),alpha=False)
            thumbs.append(Image.frombytes('RGB',(pix.width,pix.height),pix.samples))
        img=Image.new('RGB',(thumbs[0].width*4,thumbs[0].height*2),'#e5dfd0')
        for i,thumb in enumerate(thumbs):img.paste(thumb,((i%4)*thumb.width,(i//4)*thumb.height))
        img.save(E/'print-spread.jpg',quality=87)
        for i,name in [(5,'workshop'),(6,'trial')]:
            pix=doc[i].get_pixmap(matrix=fitz.Matrix(1.02,1.02),alpha=False)
            Image.frombytes('RGB',(pix.width,pix.height),pix.samples).save(E/(name+'.jpg'),quality=88)
        # Independently locate the 50 mm horizontal calibration bar among PDF path segments.
        rulings=[abs(item[2].x-item[1].x)*25.4/72 for d in doc[0].get_drawings() for item in d['items'] if item[0]=='l' and abs(item[2].y-item[1].y)<.001]
        length=min(rulings,key=lambda a:abs(a-50));assert abs(length-50)<.14,length
        print('PDF reopened;',len(doc),'A4 pages; ruler',round(length,3),'mm')
def coupon():
    # Use the three retained card planes and cross-check their observability against the complete tunnel.
    for shift,expected in [(0,85),(8,52)]:
        clear=[]
        for layers in [(0,3),(0,1,2,3,4)]:
            count=0
            for bx,by in product(range(1,18),range(52,57)):
                good=True
                for i in layers:
                    ratio=(42+8*i)/82
                    point=(146+bx*ratio-(shift if i==3 else 0),43+(by-43)*ratio)
                    good=good and within(point,silhouette(146,i))
                count+=good
            clear.append(count)
        assert clear==[expected,expected],clear
        print(f'Right-window coupon / full book: dx={shift} mm -> {clear[0]}/{clear[1]} clear samples (85 each).')
    # Stand placement from actual PDF path coordinates, not the generated page string.
    with fitz.open(P/'print-at-100.pdf') as doc:
        segments=[(item[1],item[2]) for shape in doc[6].get_drawings() for item in shape['items'] if item[0]=='l']
        mm=25.4/72
        lines=sorted({round(start.y*mm,2) for start,end in segments if abs(start.y-end.y)<.002 and abs((end.x-start.x)*mm-58)<.04 and 174<start.y*mm<225})
        assert len(lines)==3 and abs(lines[2]-lines[0]-40)<.05 and abs(lines[2]-lines[1]-24)<.05,lines
        print('PDF trial card baseline depths:',[round(lines[-1]-v,2) for v in reversed(lines)],'mm.')

def browser():
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-crashpad-for-testing','--no-zygote','--single-process','--disable-gpu','--disable-dev-shm-usage'])
        page=b.new_page(viewport={'width':1150,'height':820},device_scale_factor=1);errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        server=ThreadingHTTPServer(('127.0.0.1',0), partial(SimpleHTTPRequestHandler,directory=P))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        root=f'http://127.0.0.1:{server.server_port}/'
        page.goto(root+'index.html');page.evaluate('document.fonts.ready')
        imgs=[]
        for i,name in enumerate(TITLES):
            page.get_by_role('button',name=MARKS[i]+' '+name).click()
            assert page.locator('#title').inner_text()==name
            assert page.locator('#draw use').count()==6
            data=page.locator('.stage').screenshot();imgs.append(Image.open(BytesIO(data)).convert('RGB'))
            if i==0:page.screenshot(path=E/'desktop.jpg',type='jpeg',quality=84)
        page.locator('#eye').focus();page.keyboard.press('End');assert page.locator('#offset').inner_text()=='3 mm'
        page.keyboard.press('Home');assert page.locator('#offset').inner_text()=='-3 mm'
        page.locator('#mode').click(); assert page.locator('#draw polygon').count()==20
        page.locator('.stage').screenshot(path=E/'side.png')
        page.locator('#mode').click()
        page.locator('#cal summary').click()
        page.locator('#resetCal').click()
        assert '85/85' in page.locator('#reading').inner_text()
        def move(id,value):
            page.locator('#'+id).fill(str(value))
        move('drift',8)
        assert '52/85' in page.locator('#reading').inner_text()
        page.screenshot(path=E/'calibration.jpg',type='jpeg',quality=83,full_page=True)
        move('gap',7); assert '54/85' in page.locator('#reading').inner_text()
        move('gap',9); assert '51/85' in page.locator('#reading').inner_text()
        page.locator('#resetCal').click(); assert '85/85' in page.locator('#reading').inner_text()
        page.locator('#cal summary').click()
        with page.expect_download() as result:page.get_by_role('link',name='下载 A4 剪装册 ↓').click()
        with tempfile.TemporaryDirectory() as tmp:
            downloaded=Path(tmp)/'download.pdf';result.value.save_as(downloaded)
            assert downloaded.read_bytes()==(P/'print-at-100.pdf').read_bytes()
        page.set_viewport_size({'width':390,'height':844});page.get_by_role('button',name='◇ 车里的她').click()
        assert page.evaluate('document.documentElement.scrollWidth==innerWidth')
        page.screenshot(path=E/'mobile.jpg',type='jpeg',quality=83,full_page=True)
        page.reload();assert page.locator('#title').inner_text()==TITLES[0];assert not errors,errors
        width=390;height=round(imgs[0].height*width/imgs[0].width)
        montage=Image.new('RGB',(width*3,height))
        for i,img in enumerate(imgs):montage.paste(img.resize((width,height),Image.Resampling.LANCZOS),(i*width,0))
        montage.save(E/'three-windows.jpg',quality=92)
        print('Chromium',b.version,'3 windows, 6 layers, parallax endpoints, side/back, download, reload, small viewport passed')
        print('Dry fit: right window, x=+8 mm, pitch 7/8/9 gives 54/52/51 of 85. Reset restores 85.')
        b.close();server.shutdown();server.server_close()
if __name__=='__main__':
    for action in (sys.argv[1:] or ['scan','geometry','pdf','coupon','browser']):globals()[action]()
