"""Play, compare exact branches, and retry, using only visible game controls."""
import argparse,json,shutil,threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from playtest import Quiet,ROOT
from reviewtest import choose

def main(out):
    out.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    results=[];errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        for w,h in [(1280,900),(1024,768),(768,1024),(390,844),(320,720)]:
            ctx=browser.new_context(viewport={'width':w,'height':h},is_mobile=w<=390,has_touch=w<=768)
            page=ctx.new_page()
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            choose(page,'A1',[0,2])
            choose(page,'H7',[0])
            assert '本章惜败' in page.locator('#desk').inner_text()
            lost=[page.locator('#blackScore').inner_text(),page.locator('#whiteScore').inner_text()]
            assert lost==['34','30']
            page.reload();page.locator('#commit').click()
            assert page.locator('[data-errors]').inner_text()=='东南、南 / 北'
            if w==1280:page.screenshot(path=out/'desktop-review.png',full_page=True)
            page.locator('#compare').click()
            assert '可选 B8、H2' in page.locator('#lineInfo').inner_text()
            branches=[]
            for i,expected in enumerate([['A1','B8','H7','G7','跳过','H2'],['B8','H2','A1','跳过','H7','G7']]):
                page.locator(f'[data-branch="{i}"]').click()
                assert page.locator('[data-step]').all_text_contents()==expected
                first=page.locator('#lineInfo').inner_text()
                if i==1:assert '黑方可选 H2' in first
                if (w in (1024,768) and i==1) or (w<=390 and i==0):
                    page.screenshot(path=out/f'compare-{w}x{h}.png')
                after=[]
                for index in range(len(expected)):
                    page.locator(f'[data-step="{index}"]').click()
                    after.append(page.locator('#lineInfo').inner_text())
                assert ('−4' if i==0 else '+14') in after[-1]
                branches.append({'moves':expected,'firstFrame':first,'lastFrame':after[-1]})
            assert page.evaluate('document.documentElement.scrollWidth === window.innerWidth')
            assert page.locator('#dialog').evaluate('d=>d.scrollWidth===d.clientWidth')
            page.locator('#close').click()
            page.locator('#commit').click()
            assert page.locator('.move').count()==0
            for coordinate,dirs in [('B8',[0]),('A1',[2,3,4]),('H7',[0,7])]:
                choose(page,coordinate,dirs)
            assert '本章胜出' in page.locator('#desk').inner_text()
            assert page.locator('#blackScore').inner_text()=='25' and page.locator('#whiteScore').inner_text()=='39'
            page.locator('[data-ply="0"]').click()
            assert page.locator('[data-errors]').inner_text()=='无 / 无'
            if w==390:page.screenshot(path=out/'touch-correct.png',full_page=True)
            results.append({'size':[w,h],'lostBlackWhite':lost,'correctedBlackWhite':[25,39],'branches':branches,'horizontalOverflow':False})
            ctx.close()
        version=browser.version;browser.close()
    server.shutdown();assert not errors,errors
    report={'browser':version,'viewports':results,'pageErrors':errors}
    (out/'strategy-playtest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('Compared two full lines, replayed the mistake and retried in',len(results),'viewports. Page errors:',errors)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True);main(parser.parse_args().out)
