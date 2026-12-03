"""Validate physical PDF, original sources, all seam pixels, story permutations and user flow."""
import hashlib
from itertools import product
from pathlib import Path
import sys, os
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from xml.etree import ElementTree as ET
import fitz
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from illustrate import LEAVES, band

def pixels(page):
    px=page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False)
    return Image.frombytes('RGB',(px.width,px.height),px.samples)
def main():
    dest=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'evidence';dest.mkdir(parents=True,exist_ok=True)
    doc=fitz.open(ROOT/'editions/night-street.pdf');mm=72/25.4
    assert len(doc)==8
    for page in doc:
        assert abs(page.rect.width/mm-210)<.3 and abs(page.rect.height/mm-297)<.3
    for i in range(6):
        p=doc[i+2];s=p.get_text().replace(' ','')
        for phrase in LEAVES[i][1:4]:
            assert phrase in s,(i,phrase)
        horizontal=[]
        for d in p.get_drawings():
            r=d['rect']
            if r.height<.2 and abs(r.width/mm-100)<.3:horizontal.append(r)
        assert any(abs(r.y0/mm-246)<.3 for r in horizontal)
    print('8 A4 pages; six original pages have all poem text; each calibration stroke measures 100±0.3 mm.')
    assert '到圆点停剪' in doc[0].get_text()
    for i in range(6):
        page=doc[i+2]
        marks=page.get_drawings()
        for y in (120,165):
            assert any(abs(d['rect'].x0/mm-22.5)<.15 and abs(d['rect'].x1/mm-204)<.15
                       and abs(d['rect'].y0/mm-y)<.15 and d['rect'].height<.1 for d in marks)
        for b in range(3):
            r=fitz.Rect(22.5*mm,(75+45*b)*mm,202.5*mm,(120+45*b)*mm)
            assert LEAVES[i][b+1] in page.get_text(clip=r)
    pixels(doc[0]).resize((540,764)).save(dest/'assembly.png')
    pixels(doc[2]).resize((540,764)).save(dest/'print-leaf.png')
    triplets=list(product(range(6), repeat=3))
    assert len({''.join(LEAVES[i][b+1] for b,i in enumerate(t)) for t in triplets})==216
    for b in range(3):assert len({hashlib.sha256(band(b,i).encode()).digest() for i in range(6)})==6
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)));thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
            page=browser.new_page(viewport={'width':1280,'height':850},device_scale_factor=1)
            url=f'http://127.0.0.1:{server.server_port}';page.goto(url);page.evaluate('document.fonts.ready');page.screenshot(path=dest/'desktop.png',full_page=True)
            for width in (1200,320):
                page.set_viewport_size({'width':width,'height':800})
                for step in (0,1):
                    if step:
                        page.get_by_role('button',name='柜台上一叶').click()
                        page.get_by_role('button',name='路面下一叶').focus()
                        page.keyboard.press('Space')
                    tree=page.locator('main').aria_snapshot()
                    for row,i in enumerate((0,5,1) if step else (0,0,0)):
                        assert tree.count(LEAVES[i][row+1])==1,(width,step,row,tree)
                page.get_by_role('button',name='柜台下一叶').click()
                page.get_by_role('button',name='路面上一叶').click()
            page.set_viewport_size({'width':1280,'height':850})
            print('1200px and 320px actual accessibility trees: each original and changed line exactly once; pointer/Space case 162.')
            for b in range(3):
                for k in range(b+1):page.locator('.picker').nth(b).get_by_role('button').nth(1).click()
            assert page.locator('#folio').inner_text().endswith('02 · 03 · 04')
            page.screenshot(path=dest/'mixed.png',full_page=True)
            page.get_by_role('button',name='纸本翻叶单',exact=True).click()
            rows=[line.replace('\n','') for line in page.locator('#slip-list li').all_inner_texts()]
            assert rows==['屋上　02 修表间向左翻过 1 张','柜台　03 缝衣店向左翻过 2 张','路面　04 面包房向左翻过 3 张'],rows
            page.screenshot(path=dest/'paper-route.png',full_page=True)
            with page.expect_download() as slip:page.get_by_role('button',name='保存 A6 翻叶单').click()
            slip.value.save_as(dest/'paper-route-234.svg')
            card=ET.parse(dest/'paper-route-234.svg').getroot()
            assert (card.get('width'),card.get('height'))==('148mm','105mm')
            ctext=''.join(card.itertext())
            for b,i in enumerate((1,2,3)):assert LEAVES[i][b+1] in ctext and f'向左翻过 {i} 张' in ctext
            for triple,actions in zip(triplets,page.evaluate('(codes)=>codes.map(bandActions)',triplets)):
                for b,i in enumerate(triple):
                    r=actions[b]
                    assert (r['moved'],r['number'],r['phrase'],r['store'])==(i,f'{i+1:02}',LEAVES[i][b+1],LEAVES[i][0])
                    assert (r['motion']=='保留第一叶')==(i==0)
            print('216 digital-to-paper instructions verified, including first and last leaf; 234 card downloaded at true A6, cut stop geometry and all 18 trimmed text bands agree.')
            page.keyboard.press('Escape')
            assert page.locator('#open-slip').evaluate('(b)=>b===document.activeElement')
            page.reload();assert page.locator('#folio').inner_text().endswith('02 · 03 · 04')
            page.set_viewport_size({'width':390,'height':844});page.screenshot(path=dest/'mobile.png',full_page=True);assert page.evaluate('document.documentElement.scrollWidth')==390
            with page.expect_download() as info:page.get_by_text('保存明信片').click()
            info.value.save_as(dest/'postcard-234.svg');docsvg=ET.parse(dest/'postcard-234.svg');assert docsvg.getroot().get('width')=='180mm'
            # Full-scale rasterised boundary lines of the actual SVG selected by digital and physical editions.
            cuts={}
            with TemporaryDirectory() as tmp:
                for b,i in product(range(3),range(6)):
                    node=page.locator(f'#s{b}{i}').evaluate('(e)=>e.innerHTML')
                    page.evaluate("""(s)=>{let d=document.querySelector('#sample');if(!d){d=document.createElement('div');d.id='sample';d.style.cssText='position:fixed;top:0;left:0;width:900px;height:225px;z-index:999';document.body.append(d)}d.innerHTML=s;}""",node)
                    page.set_viewport_size({'width':1050,'height':680})
                    out=Path(tmp)/'strip.png';page.locator('#sample').screenshot(path=out);im=Image.open(out).convert('RGB')
                    cuts[b,i]=[im.crop((0,2,570,3)),im.crop((0,222,570,223))]
            for b,a,c in product(range(2),range(6),range(6)):
                assert ImageChops.difference(cuts[b,a][1],cuts[b+1,c][0]).getbbox() is None
            page.evaluate("localStorage.setItem('after-shutters-leaves-v1','[null,8,-1]')");page.reload();assert page.locator('#folio').inner_text().endswith('01 · 01 · 01')
            page.get_by_role('button',name='路面上一叶').focus();page.keyboard.press('Enter');assert page.locator('#folio').inner_text().endswith('01 · 01 · 06')
            assert page.request.get(url+'/editions/night-street.pdf').body().startswith(b'%PDF')
            browser.close()
    finally:server.shutdown();server.server_close()
    print('216 unique poems; 72 actual image-strip pixel pairs; 390px layout; reload, broken state, keyboard wrap, independent turns, SVG download and PDF link exercised.')
if __name__=='__main__':main()
