"""Exercise the actual browser and PDFs, saving new evidence into an empty directory."""
from pathlib import Path
import argparse,json,math
from PIL import Image
from functools import partial
from threading import Thread
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import fitz
from playwright.sync_api import sync_playwright
from ledger import ROOT,cards,explore,replay

def require_error(fn,wanted):
    try:fn()
    except ValueError as e:assert str(e)==wanted,(e,wanted)
    else:raise AssertionError(wanted)

def inspect_print(out):
    montage=Image.new('RGB',(6*178,2*256),'#c7cab9')
    maxima=[]
    for j,filename in enumerate(('demo/cards-a4.pdf','answers/answer-key.pdf')):
        with fitz.open(ROOT/filename) as doc:
            assert len(doc)==6
            front=[]
            for i,page in enumerate(doc):
                p=page.get_pixmap(matrix=fitz.Matrix(.85,.85),alpha=False)
                img=Image.frombytes('RGB',(p.width,p.height),p.samples)
                if j==1 and i>=4:img.save(out/('finale-'+str(i%2)+'.png'))
                img.thumbnail((174,250));montage.paste(img,(178*i,256*j))
                dots=[]
                for draw in page.get_drawings():
                    r=draw['rect'];f=draw['fill']
                    if f and abs(f[0]-.1451)<.0002 and 1.4<r.width<1.6 and 1.4<r.height<1.6:
                        dots.append(((r.x0+r.x1)/2,(r.y0+r.y1)/2))
                assert len(dots)==len(cards()[i//2]['points']),(i,len(dots))
                if i%2==0:front=dots
                else:
                    mm=max(math.hypot(x+xx-page.rect.width,y-yy)*25.4/72 for (x,y),(xx,yy) in zip(front,dots))
                    assert mm<.26,mm
                    maxima.append(round(mm,4))
    montage.save(out/'print-proof.png')
    return maxima
def main(out):
    data=cards();stats=[explore(c) for c in data];checks={}
    for c,stat in zip(data,stats):
        r=stat['example'];ev=[(i%2,v) for i,v in enumerate(r[1:])];assert replay(c,ev)==[]
        require_error(lambda:replay(c,ev[:-1]),'仍有必走线')
        require_error(lambda:replay(c,[ev[0],(0,ev[1][1])]),'针面错误')
    # A physically possible prefix that returns to a used edge on its original face.
    require_error(lambda:replay(data[1],[(0,2),(1,8),(0,1),(1,8),(0,1)]),'重复线段')
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/index.html'
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        page=b.new_page(viewport={'width':1250,'height':840},device_scale_factor=1)
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url);page.evaluate('document.fonts.ready')
        page.screenshot(path=out/'desktop.png')
        drawing=page.locator('#drawing').inner_html()
        page.locator('#flip').click();page.locator('[data-hole="2"]').click();assert '翻回' in page.locator('#status').inner_text()
        page.locator('#flip').click();assert drawing==page.locator('#drawing').inner_html()
        page.locator('[data-hole="2"]').focus();page.keyboard.press('Enter');assert page.locator('#face').inner_text().startswith('背面')
        page.reload();assert '2 孔' in page.locator('#instruction').inner_text()
        page.locator('#undo').click();assert page.locator('#undo').is_disabled()
        for i,(c,stat) in enumerate(zip(data,stats)):
            page.locator(f'[data-card="{i}"]').click()
            if i==1:
                for n in stat['dead_example'][1:]:page.locator(f'[data-next="{n}"]').click()
                assert '无线可走' in page.locator('#status').inner_text()
                page.screenshot(path=out/'dead-end.png')
                while page.locator('#undo').is_enabled():page.locator('#undo').click()
            for n in stat['example'][1:]:
                page.locator(f'[data-hole="{n}"]').click()
            assert '已完成' in page.locator('#instruction').inner_text()
            page.reload();assert '已完成' in page.locator('#instruction').inner_text()
        page.locator('#journal summary').click();page.locator('#seek').focus();page.keyboard.press('Home')
        assert '回看' in page.locator('#indicator').inner_text()
        page.locator('#live').click();assert '已完成' in page.locator('#instruction').inner_text()
        with page.expect_download() as d:page.locator('#export').click()
        record=json.loads(Path(d.value.path()).read_text());assert record['path']==stats[-1]['example'] and record['remaining']==[[],[]]
        page.locator('#journal summary').click();page.locator('#flip').click();page.screenshot(path=out/'finished.png')
        mobile=b.new_page(viewport={'width':360,'height':800},is_mobile=True,has_touch=True)
        mobile.goto(url);mobile.locator('[data-next="2"]').tap()
        assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
        mobile.screenshot(path=out/'mobile.png',full_page=True)
        assert not errors,errors;b.close()
    server.shutdown();server.server_close()
    mm=inspect_print(out)
    result=dict(enumerations=stats,pdf_duplex_max_mm=mm,tests=['reject same face, repeated edge, missed required edge','all three solved via SVG, double flip same geometry','wrong face, keyboard sew, touch sew, undo, dead end recovery','reload saved complete and partial paths, seek, export verified','360px no horizontal overflow, twelve raster proofs and extracted PDF dots'])
    (out/'check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('out',type=Path);args=ap.parse_args()
    if args.out.exists() and any(args.out.iterdir()):ap.error('请选择空的证据目录')
    args.out.mkdir(parents=True,exist_ok=True);main(args.out)
