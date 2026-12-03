"""Read the numbered exercises from the delivered PDF, sample only the left disc, transcribe via UI."""
import csv,re,sys
from math import radians,sin,cos
from pathlib import Path
from tempfile import TemporaryDirectory
from functools import partial
from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import fitz
from playwright.sync_api import sync_playwright
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
root=Path(sys.argv[1]).resolve()
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'
mm=25.4/72
with sync_playwright() as p,TemporaryDirectory() as temp:
    b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--no-zygote','--single-process','--disable-gpu','--disable-crashpad-for-testing','--disable-dev-shm-usage'])
    pg=b.new_page(has_touch=True)
    for w,h in [(320,568),(375,667),(390,844)]:
        pg.set_viewport_size({'width':w,'height':h})
        pg.goto(url+'/index.html#e=1&r=5&p=11&d=-1')
        pg.locator('#next').scroll_into_view_if_needed()
        scroll=pg.evaluate('scrollY');before=pg.locator('#phase').inner_text()
        pg.locator('#next').tap()
        seen=pg.evaluate("""()=>{let m=document.querySelector('#disc').getScreenCTM(),btn=document.querySelector('#next').getBoundingClientRect();return [m.f-60*m.d,m.f+60*m.d,btn.top,btn.bottom,scrollY]}""")
        assert seen[0]>=0 and seen[1]<=h and seen[2]>=0 and seen[3]<=h and seen[4]==scroll
        assert '55° · 白' in before and '60° · 黑' in pg.locator('#phase').inner_text()
        print(w,h,'screen y of disc and button',list(map(round,seen[:4])),'stationary viewport on manual step 11 white -> 12 black')
    with pg.expect_download() as dl:pg.get_by_role('link',name='下载 A4 折页').click()
    fn=Path(temp)/'folio.pdf';dl.value.save_as(fn)
    doc=fitz.open(fn)
    pg.locator('#workLink').tap()
    for pgno,slug in enumerate(['opening','return','offbeat']):
        pg.locator('#edition').select_option(slug)
        page=doc[pgno]
        notes=page.get_text().split('遮谱读墨')[-1]
        radius=int(re.search(r'环\s*\d+\s*/\s*(\d+) mm',notes)[1])
        ticks=list(map(int,re.findall(r'(\d+)\s*□',notes)))
        assert len(ticks)==10
        cut=next(d['rect'] for d in page.get_drawings() if d['type']=='fs' and 119<d['rect'].width*mm<120)
        cx,cy=(cut.x0+cut.x1)/2,(cut.y0+cut.y1)/2
        z=4;pix=page.get_pixmap(matrix=fitz.Matrix(z,z))
        def read(k):
            th=radians(5*k)
            return 'B' if max(pix.pixel(int((cx+radius/mm*sin(th))*z),int((cy-radius/mm*cos(th))*z)))<128 else 'W'
        expected={s:[read((k if i<5 else -k)+s) for i,k in enumerate(ticks)] for s in range(-2,3)}
        pg.locator('#compare').tap()
        assert '0/10' in pg.locator('#matches').inner_text()
        for shift in [-2,0,2]:
            readings=expected[shift]
            for i,v in enumerate(readings):pg.locator('.observed').nth(i).select_option(v)
            pg.locator('#compare').tap()
            counts=[sum(a!=b for a,b in zip(readings,v)) for v in expected.values()]
            assert '依次为 '+'、'.join(map(str,counts))+'。' in pg.locator('#diagnosis').inner_text()
            assert '候选为 '+(str(shift) if shift<1 else '+2')+'。' in pg.locator('#diagnosis').inner_text()
            print(slug,shift,''.join(readings),'mismatches',counts)
        if pgno==2:
            pg.locator('#length').fill('48.5')
            assert '97.00%' in pg.locator('#scale').inner_text() and '116.40 mm' in pg.locator('#scale').inner_text()
            with pg.expect_download() as dl:pg.locator('#export').tap()
            file=Path(temp)/'observed.csv';dl.value.save_as(file)
            with file.open() as f:rows=list(csv.DictReader(f))
            assert [r['ink_observed'] for r in rows]==expected[2] and [r['ink_nominal'] for r in rows]==expected[0]
            pg.reload()
            assert [e.input_value() for e in pg.locator('.observed').all()]==expected[2]
            pg.locator('#length').fill('0');pg.locator('#export').tap()
            assert '大于零' in pg.locator('#scale').inner_text()
            for f in pg.locator('.observed').all():f.select_option('')
            pg.locator('.observed').first.select_option(expected[0][0])
            pg.locator('#compare').tap()
            labels=[str(s) if s<1 else '+'+str(s) for s,v in expected.items() if v[0]==expected[0][0]]
            assert len(labels)>1 and '候选为 '+'、'.join(labels)+'。' in pg.locator('#diagnosis').inner_text()
            print('partial observation transparent tie:',labels,'; 0 mm rejected, 48.5 mm -> 97% and 116.4 mm, CSV and page reopens match.')
    b.close()
