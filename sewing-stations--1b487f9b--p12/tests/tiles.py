"""Join downloaded PDF pages using only their printed registration crosses, then measure punch coordinates."""
import sys,json,shutil
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import fitz
root=Path(__file__).resolve().parents[1];dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
plan=json.loads((root/'evidence/three-bands.json').read_text())
plan.update(length=520,head=14,tail=22,paper='Letter')
for sta,centre,width,clear in zip(plan['stations'],[14,175.333,272.8,345.8,498],[0,8,15,8,0],[0,1,1.25,1,0]):
    sta.update(c=centre,w=width,a=clear)
def measure(path,expected):
    mm=25.4/72
    with fitz.open(path) as doc:
        assert len(doc)==3
        offset=0;previous=None;allholes=[];overlaps=[]
        for i,page in enumerate(doc):
            assert abs(page.rect.width*mm-279.4)<.001 and abs(page.rect.height*mm-215.9)<.001
            holes=[];upper=[];lower=[];rulers=[];edges=[]
            for draw in page.get_drawings():
                for op in draw['items']:
                    if op[0]!='l':continue
                    x,y,X,Y=[round(v*mm,3) for pt in op[1:] for v in pt]
                    if x==X and (y,Y)==(60.5,65.5):holes.append(round(x-16,3))
                    if x==X and (y,Y)==(49,53):upper.append(round(x-16,3))
                    if x==X and (y,Y)==(73,77):lower.append(round(x-16,3))
                    if (y,Y)==(101,101):rulers.append(round(X-x,3))
                    if (y,Y)==(46,46):edges.append(round(X-x,3))
            assert sorted(upper)==sorted(lower) and len(upper)==(2 if i==1 else 1)
            assert rulers==[100] and len(edges)==1 and edges[0]<=247.4
            regs=sorted(upper)
            if previous is not None:
                lastend,lastmark=previous
                offset=round(lastmark-regs[0],3)
                overlaps.append(round(lastend-offset,3))
            values=[round(x+offset,3) for x in holes];allholes.extend(values)
            previous=(round(offset+edges[0],3),round(offset+regs[-1],3))
            assert f'Page {i+1} of 3' in page.get_text()
            print(path.name,'page',i+1,'origin from paired crosses',offset,'mm; holes',values,'100 mm calibration')
            if path.name=='520-head.pdf' and i==1:
                page.get_pixmap(matrix=fitz.Matrix(1.4,1.4)).save(dest/'middle-page.png')
        assert abs(previous[0]-520)<.002 and overlaps==[12,12],(previous,overlaps)
        assert sorted(set(allholes))==sorted(expected),(allholes,expected)
        print('joined span',previous[0],'mm; overlaps',overlaps,'unique holes',len(set(allholes)),'cross-sheet first/last distance',round(max(allholes)-min(allholes),3),'mm')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1360,'height':938})
    page.goto(f'http://127.0.0.1:{server.server_port}/')
    page.locator('#file').set_input_files({'name':'legacy.json','mimeType':'application/json','buffer':json.dumps(plan).encode()})
    assert page.locator('#output').input_value()=='single' and page.locator('#pdf').is_disabled()
    page.locator('#output').select_option('tiles')
    assert '3 张' in page.locator('#capacity').inner_text() and page.locator('#pdf').is_enabled()
    def export(id,name):
        with page.expect_download() as info:page.locator('#'+id).click()
        info.value.save_as(dest/name)
    export('pdf','520-head.pdf');export('save','520-plan.json')
    page.locator('#stations button').nth(1).click()
    page.screenshot(path=dest/'tile-workbench.png',full_page=True)
    page.locator('#origin').select_option('tail');export('pdf','520-tail.pdf')
    coord=[14,170.333,180.333,264.05,281.55,340.8,350.8,498]
    measure(dest/'520-head.pdf',coord)
    measure(dest/'520-tail.pdf',[round(520-x,3) for x in coord])
    page.locator('#preset').select_option('five')
    page.locator('#file').set_input_files(dest/'520-plan.json')
    assert page.locator('#output').input_value()=='tiles' and page.locator('#origin').input_value()=='head'
    export('pdf','reopened-520.pdf');assert (dest/'reopened-520.pdf').read_bytes()==(dest/'520-head.pdf').read_bytes()
    browser.close()
