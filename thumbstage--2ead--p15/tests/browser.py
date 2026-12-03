"""Operate the entry point on two devices and export the browser's real A4 output."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import argparse,json,shutil
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parent.parent
EV=ROOT/'evidence'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def main():
    args=argparse.ArgumentParser()
    args.add_argument('--chromium',default=shutil.which('chromium'))
    opts=args.parse_args()
    EV.mkdir(exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{server.server_port}'
    results={}
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=opts.chromium,args=['--disable-dev-shm-usage'])
        for name,w,h in [('desktop',1280,800),('mobile',390,844)]:
            mobile=name=='mobile'
            ctx=browser.new_context(viewport={'width':w,'height':h},is_mobile=mobile,has_touch=mobile,
                reduced_motion='reduce' if mobile else 'no-preference')
            page=ctx.new_page(); errors=[]
            page.on('pageerror',lambda error: errors.append(str(error)))
            page.on('response',lambda response: errors.append(str(response.status)+' '+response.url) if response.status>=400 else None)
            page.goto(base+'/index.html');page.evaluate('document.fonts.ready')
            click=lambda loc: loc.tap() if mobile else loc.click()
            expect(page.locator('#prev')).to_be_disabled()
            tracks=[]
            for i,track in enumerate(('水脊','队列','月光')):
                button=page.locator('[data-grip]').nth(i)
                if mobile: button.tap()
                else: button.focus();button.press('Enter')
                expect(page.locator('#sceneName')).to_have_text(track)
                for j in range(8):
                    expect(page.locator('#leafNo')).to_have_text(f'LEAF {1+i+3*j:02}')
                    if j!=7: click(page.locator('#next'))
                expect(page.locator('#next')).to_be_disabled()
                click(page.locator('#play'));expect(page.locator('#progress')).to_have_text('01 / 08')
                # All eight leaves also run at the public playback speed.
                expect(page.locator('#playText')).to_have_text('重放本场',timeout=7500)
                tracks.append({'track':track,'rectos':[1+i+3*j for j in range(8)],'replay_finished':True})
            click(page.locator('[data-grip]').nth(0));click(page.locator('#play'))
            expect(page.locator('#progress')).to_have_text('02 / 08');click(page.locator('#play'))
            at=page.locator('#progress').inner_text();page.wait_for_timeout(700)
            assert page.locator('#progress').inner_text()==at
            click(page.locator('[data-grip]').nth(1 if mobile else 0))
            click(page.locator('#strip button').nth(5))
            page.locator('#plate').evaluate('(el) => el.decode()')
            page.evaluate('window.scrollTo(0,0)');page.wait_for_timeout(300);page.screenshot(path=EV/f'{name}.png')
            click(page.locator('#loupe'));expect(page.locator('#detail')).to_be_visible()
            expect(page.locator('#detailTitle')).to_contain_text('第 6 幕')
            expect(page.locator('#cropImage')).to_have_attribute('href','plates/17.svg' if mobile else 'plates/16.svg')
            if mobile:
                page.wait_for_timeout(280);page.screenshot(path=EV/'bird-detail-mobile.png')
                click(page.locator('#closeDetail'))
            else:
                page.keyboard.press('Escape');expect(page.locator('#loupe')).to_be_focused()
            expect(page.locator('#detail')).not_to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert page.locator('#strip img').evaluate_all('(els)=>els.every(e=>e.complete&&e.naturalWidth>0)')
            click(page.locator('nav a').first);expect(page.locator('#binding')).to_have_attribute('open','')
            expect(page.locator('#bindingRows tr')).to_have_count(3)
            click(page.locator('.printLink'));expect(page.locator('.sheet')).to_have_count(4)
            if not mobile:
                page.pdf(path=ROOT/'thumbstage-a4.pdf',prefer_css_page_size=True,print_background=True,display_header_footer=False)
            click(page.get_by_role('link',name='先印一张七叶试片'));expect(page.locator('.sheet')).to_have_count(1)
            if not mobile:
                page.pdf(path=ROOT/'thumbstage-sample-a4.pdf',prefer_css_page_size=True,print_background=True,display_header_footer=False)
            click(page.get_by_role('link',name='在屏幕上核对试片'))
            expect(page.locator('#mode')).to_have_value('sample')
            expect(page.locator('#round')).to_have_text('第 1 / 2 轮')
            assert not errors, errors
            results[name]={'viewport':[w,h],'tracks':tracks,'paused_at':at,'errors':errors,'overflow':False}
            ctx.close()
        browser.close()
    server.shutdown()
    (EV/'browser.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(results,ensure_ascii=False))
if __name__=='__main__': main()
