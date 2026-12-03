"""Exercise both readings, record desktop/touch snapshots, rasterize actual PDF."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from functools import partial
from PIL import Image, ImageOps, ImageDraw
import fitz, json
BASE=Path(__file__).resolve().parents[1]; out=BASE/'evidence'/'v3';out.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(BASE)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'; seen={}; errors=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=which('chromium'),args=['--no-sandbox'])
    for name,w,h in [('desktop',1280,850),('touch',390,844)]:
        page=b.new_page(viewport={'width':w,'height':h},has_touch=name=='touch',reduced_motion='reduce' if name=='touch' else 'no-preference')
        page.on('pageerror',lambda e:errors.append(str(e)));page.goto(url);page.wait_for_selector('#title');page.evaluate('document.fonts.ready')
        page.screenshot(path=str(out/f'{name}.png'))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        for mode in ['glove','hands']:
            page.locator(f'[data-mode={mode}]').click()
            ids=[]
            for k in range(6):
                if k:
                    if name=='touch':page.locator('#next').tap()
                    else:page.keyboard.press('ArrowRight')
                ids.append(page.locator('#picture').get_attribute('src'))
                page.locator('#picture').evaluate('e=>e.decode()')
            assert page.locator('#next').is_disabled()
            seen[name+'_'+mode]=ids
            page.evaluate("window.trace=[];window.obs=new MutationObserver(()=>trace.push(document.querySelector('#picture').getAttribute('src')));obs.observe(document.querySelector('#picture'),{attributes:true,attributeFilter:['src']})")
            page.locator('#play').click();page.wait_for_timeout(350);page.locator('#play').click()
            assert page.locator('#play').inner_text()=='继续翻动'
            page.locator('#play').click()
            page.wait_for_function("document.querySelector('#play').textContent==='从头翻动' && document.querySelector('#next').disabled",timeout=15000)
            assert page.locator('#picture').get_attribute('src')==ids[-1]
            active=page.evaluate('obs.disconnect(); trace')
            assert active==ids,(mode,active)
            seen[name+'_'+mode+'_playback']=active
        page.locator('#tabs button').nth(2).click();page.screenshot(path=str(out/f'{name}-hands.png'))
        page.locator('#inspect').click()
        assert page.locator('#poseReadout').inner_text()=='3B 面 · S 端朝上 · 可见 C 带'
        page.locator('#focusNext').click();assert '4A' in page.locator('#poseReadout').inner_text()
        page.locator('#focusPrev').click();page.screenshot(path=str(out/f'{name}-pose.png'))
        page.locator('[data-view=bench]').click()
        assert page.locator('#benchBoard').input_value()=='3'
        entries=[]
        for n in range(1,7):
            page.locator('#benchBoard').select_option(str(n))
            for layer in ['inner','free']:
                btn=page.locator(f'[data-layer={layer}]')
                if n==6 and layer=='free':
                    assert btn.is_disabled();continue
                btn.click()
                for lane,x in [('L',5),('C',33),('R',61)]:
                    page.locator(f'[data-lane={lane}]').click()
                    outer=lane!='C';exit_edge='N' if outer else 'S';enter_edge='S' if outer else 'N'
                    start,end=(exit_edge,enter_edge) if layer=='free' else ('中线' if n==1 else enter_edge,'中线' if n==6 else exit_edge)
                    expected=f'从{start}走向{end}，带中心距左边 {x} mm'
                    route=page.locator('#routeInfo').inner_text();assert expected in route,route
                    assert page.locator('#routeTitle').text_content().endswith(start+' 至 '+end)
                    entries.append([n,layer,lane,start,end,x])
        seen[name+'_bench']=entries
        page.locator('#benchBoard').select_option('3');page.locator('[data-layer=free]').click();page.locator('[data-lane=C]').click()
        assert page.evaluate('document.querySelector("dialog").scrollWidth<=document.querySelector("dialog").clientWidth')
        page.screenshot(path=str(out/f'{name}-bench.png'))
        link=page.locator('#benchView a');assert link.get_attribute('href').endswith('#page=7')
        resp=page.request.get(url+link.get_attribute('href'));assert resp.ok and resp.body().startswith(b'%PDF-')
        page.keyboard.press('Escape');assert not page.locator('#inspector').is_visible()
        assert page.evaluate("document.activeElement.id==='inspect'")
        page.close()
    b.close()
server.shutdown()
assert not errors,errors
pdf=fitz.open(BASE/'print/toybook.pdf');assert len(pdf)==7
pages=[]; report=[]; guide_openings=[]
for i,p in enumerate(pdf):
    mm=lambda z:round(z*25.4/72,2)
    pix=p.get_pixmap(matrix=fitz.Matrix(1.45,1.45),alpha=False); im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
    thumb=im.copy();thumb.thumbnail((320,452));pages.append(thumb)
    words=p.get_text(); assert '/ 07' in words or '/07' in words.replace(' ','')
    sizes=[]
    if i<3:
        # Detect the original full-plate background rectangles in PDF vectors.
        for d in p.get_drawings():
            r=d['rect']; w,h=mm(r.width),mm(r.height)
            if abs(w-66)<.3 and abs(h-78)<.3:sizes.append((w,h))
        assert len(sizes)>=4,(i,sizes)
    if i==6:
        for d in p.get_drawings():
            r=d['rect']; w,h=mm(r.width),mm(r.height)
            if abs(w-66)<.1 and abs(h-78)<.1:sizes.append((w,h))
            if abs(h-5)<.03 and abs(w-3.35)<.03:
                clear=mm(r.width-d['width']);guide_openings.append(clear)
        assert len(guide_openings)==12 and all(abs(g-3.0)<.02 for g in guide_openings),guide_openings
        assert len(sizes)==2,sizes
        assert '双板小样' in words and '50 mm' in words
    if i in [0,3,4,5,6]:
        im.thumbnail((800,1132));im.save(out/f'pdf-p{i+1}.png')
    report.append({'page':i+1,'size_mm':[mm(p.rect.width),mm(p.rect.height)],'matching_cut_rectangles_mm':sizes[:4], 'text_chars':len(words)})
sheet=Image.new('RGB',(960,1356),'#d0cbbf')
for j,im in enumerate(pages):sheet.paste(im,((j%3)*320,(j//3)*452))
sheet.save(out/'pdf-contact.png')
(out/'checks.json').write_text(json.dumps({'browser_flows':seen,'script_errors':errors,'pages':report,'registration_guide_clear_widths_mm':guide_openings},indent=2,ensure_ascii=False))
print(json.dumps(report,ensure_ascii=False));print('Both modes, 6 faces, keyboard, touch, pause/resume, playback completion and screenshots OK.')
