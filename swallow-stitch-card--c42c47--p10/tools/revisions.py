"""Reproduce the mobile touch, reversible fork and paper-code journeys on a local port."""
import argparse,json,math,re
import fitz
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
from ledger import ROOT,cards,explore

def dimensions(group):
    def box(el):
        r=el.bounding_box();return [round(r[k],3) for k in ('width','height')]
    return dict(target=box(group.locator('circle').first),digit=box(group.locator('text')))

def touch(context,page,start,end):
    c=context.new_cdp_session(page)
    for kind,point in [('touchStart',start),('touchMove',end),('touchEnd',None)]:
        c.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[{'x':point[0],'y':point[1]}] if point else []})
    c.detach();page.wait_for_timeout(180)

def state(page):
    return page.evaluate("""()=>({face:document.querySelector('#face').textContent,needle:document.querySelector('#indicator').textContent,
      path:document.querySelector('#mycode').value,remaining:document.querySelector('#missing').textContent,
      progress:document.querySelector('#count').textContent,colors:document.querySelector('#drawing').innerHTML})""")

def run(out):
    outcomes={}
    with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT))) as server,sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        ctx=b.new_context(viewport={'width':360,'height':800},is_mobile=True,has_touch=True)
        page=ctx.new_page();page.goto(f'http://127.0.0.1:{server.server_port}/')
        page.locator('[data-card="2"]').tap()
        measures=dimensions(page.locator('[data-hole="1"]'))
        assert measures['target'][0]>=44 and measures['digit'][1]>=17,measures
        closest=min(math.dist(a,b)*1.2 for c in cards() for i,a in enumerate(c['points']) for b in c['points'][i+1:])
        assert closest>measures['target'][0]
        page.screenshot(path=out/'mobile-loupe.png')
        box=page.locator('#drawing').bounding_box();start=page.locator('#drawing').evaluate('(e)=>e.scrollLeft')
        x,y=box['x']+box['width']*.84,box['y']+50
        touch(ctx,page,(x,y),(x-155,y-4))
        after=page.locator('#drawing').evaluate('(e)=>e.scrollLeft');assert after>start+30,(start,after)
        page.locator('#locate').tap();assert page.locator('#drawing').evaluate('(e)=>e.scrollLeft')==start
        page.locator('#zoom').tap();assert page.locator('#drawing svg').bounding_box()['width']<360
        page.locator('#zoom').tap();page.locator('#flip').focus();page.keyboard.press('Enter')
        assert page.locator('#face').inner_text().startswith('背面')
        for c in (cards()[-1],):
            for n,(x,y) in enumerate(c['points'],1):
                assert page.locator(f'[data-hole="{n}"]').get_attribute('transform')==f'translate({600-x} {y})'
        page.locator('#flip').focus();page.keyboard.press('Enter')
        page.locator('[data-card="1"]').tap();dead=[1,2,7,8,1,8,2,3,5,4,6,7,4]
        for n in dead[1:]:page.locator(f'[data-hole="{n}"]').tap()
        broken=state(page);assert '无线可走' in page.locator('#status').inner_text()
        assert page.locator('#junction').is_visible();page.locator('#junction').tap()
        assert page.locator('#seek').input_value()=='11'
        page.locator('#scout summary').tap()
        forecast=page.locator('#forecast').inner_text();assert '至 4 孔 · 该面无出口' in forecast and '至 5 孔 · 可再至 6' in forecast
        page.locator('#fork').tap()
        assert page.locator('#mycode').input_value()=='Y2/'+'-'.join(map(str,dead[:-1]))
        page.locator('[data-hole="5"]').tap();page.locator('[data-hole="6"]').tap()
        won=state(page);assert '已完成' in page.locator('#instruction').inner_text()
        page.screenshot(path=out/'branch-victory.png',full_page=True)
        page.reload();page.locator('#journal summary').tap();page.locator('[data-restore]').filter(has_text='死路').tap()
        assert state(page)==broken
        page.locator('[data-restore]').filter(has_text='收针').tap();assert state(page)==won
        page.locator('#paper summary').tap();page.locator('#incode').fill('Y2/1-8-7');page.locator('#readcode').tap()
        assert '不可走' in page.locator('#codeinfo').inner_text() and state(page)==won
        page.locator('#incode').fill('Y2/1-2-7');page.locator('#readcode').tap()
        assert page.locator('#mycode').input_value()=='Y2/1-2-7'
        page.reload();assert page.locator('#mycode').input_value()=='Y2/1-2-7'
        page.locator('#paper summary').tap();page.locator('#incode').fill('Y1/1-2-4');page.locator('#readcode').tap()
        assert page.locator('#mycode').input_value()=='Y1/1-2-4'
        codes=[]
        with fitz.open(ROOT/'answers/answer-key.pdf') as booklet:
            for sheet in booklet:
                code=re.search(r'Y[123]/1(?:-\d+)+',sheet.get_text()).group()
                page.locator('#incode').fill(code);page.locator('#readcode').tap()
                assert page.locator('#mycode').input_value()==code and '已完成' in page.locator('#instruction').inner_text()
                codes.append(code)
        assert len(set(codes))==3
        with fitz.open(ROOT/'demo/cards-a4.pdf') as questions:
            for i,sheet in enumerate(questions):
                caption=sheet.get_text()
                assert (f'纸码 Y{i//2+1}/' if i%2==0 else '岔路草记') in caption
                if i>=4:
                    pix=sheet.get_pixmap(matrix=fitz.Matrix(1,1),alpha=False)
                    pix.save(out/f'paper-card-{i%2}.png')
        outcomes['pdf_to_browser_pages']=len(codes)
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        outcomes.update(mobile=measures,nearest_hole_centers_px=round(closest,3),touch_pan=[start,after],fork_step=11,dead_code=broken['path'],completed_code=won['path'],forecast=forecast,restored_dead_and_win_exact=True,reopened_paper_code=True)
        b.close();server.shutdown()
    (out/'revisions.json').write_text(json.dumps(outcomes,indent=2,ensure_ascii=False));print(json.dumps(outcomes,ensure_ascii=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);args=p.parse_args()
    if args.out.exists() and any(args.out.iterdir()):p.error('请选择空的输出目录')
    args.out.mkdir(parents=True,exist_ok=True);run(args.out)
