"""Open the public lesson, predict both correctly and incorrectly, finish and replay."""
import argparse,json,shutil
from pathlib import Path
from threading import Thread
from http.server import ThreadingHTTPServer
from functools import partial
from playwright.sync_api import expect,sync_playwright
from browser import Quiet
ROOT=Path(__file__).resolve().parent.parent
def exercise(opts):
    out=opts.output;out.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
    Thread(target=server.serve_forever,daemon=True).start()
    data={}
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=opts.chromium,args=['--disable-dev-shm-usage'])
        for device,width,height in [('desktop',1280,800),('mobile',390,844)]:
            ctx=browser.new_context(viewport={'width':width,'height':height},has_touch=device=='mobile',
                                    is_mobile=device=='mobile',reduced_motion='reduce')
            page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('response',lambda r:errors.append(f'{r.status} {r.url}') if r.status>=400 else None)
            def use(locator):
                if device=='mobile': locator.tap()
                else: locator.focus();locator.press('Enter')
            page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
            use(page.get_by_role('link',name='试握',exact=True))
            expected=[]
            for grip in range(3):
                use(page.locator('[data-choice]').nth(grip))
                for turn in range(8):
                    key=grip+turn*3;seen=key+1
                    count=grip+1 if turn==0 else 3
                    expect(page.locator('.piece.short')).to_have_count(count-1)
                    expect(page.locator('.piece.key p')).to_contain_text(f'叶 {key:02}')
                    expect(page.locator('.piece.unseen')).to_have_count(1)
                    wrong=turn==1
                    use(page.get_by_role('button',name=f'叶 {key if wrong else seen:02}',exact=True))
                    expect(page.locator('#feedback')).to_contain_text('刚刚抬过' if wrong else '猜对了')
                    expect(page.locator('.piece.exposed img, .piece.exposed image')).to_have_count(1)
                    expect(page.locator('.piece.exposed p')).to_contain_text(f'叶 {seen:02}')
                    expect(page.locator('.piece.exposed p')).to_contain_text(f'第 {turn+1} 幕')
                    if turn==1 and grip==0:
                        page.evaluate('document.fonts.ready');page.wait_for_timeout(180)
                        page.screenshot(path=out/f'practice-{device}.png',full_page=True)
                    expected.append({'lift':key,'see':seen,'packet_count':count,'wrong_choice':wrong})
                    use(page.locator('#answers button'))
                expect(page.locator('#round')).to_have_text('第 1 / 8 轮')
            corrections=[]
            for grip in range(3):
                page.locator('#mode').select_option('swapped')
                use(page.locator('[data-choice]').nth(grip))
                wrong_recto=[2,3,1][grip]
                use(page.get_by_role('button',name=f'叶 {wrong_recto:02}',exact=True))
                expect(page.locator('#diagnosis')).to_contain_text(f'本应露出 {1+grip:02}')
                expect(page.locator('#diagnosis')).to_contain_text(f'实见 {wrong_recto:02}')
                expect(page.locator('.piece.exposed image')).to_have_attribute('href',f'sample-faces/{wrong_recto:02}.svg')
                if grip==2:
                    page.evaluate('document.fonts.ready');page.wait_for_timeout(280)
                    page.screenshot(path=out/f'wrong-binding-{device}.png',full_page=True)
                use(page.get_by_role('button',name='重新排成 00 至 06'))
                expect(page.locator('#mode')).to_have_value('sample')
                for j in range(2):
                    seen=grip+1+3*j
                    use(page.get_by_role('button',name=f'叶 {seen:02}',exact=True))
                    expect(page.locator('.piece.exposed p')).to_contain_text(f'叶 {seen:02}')
                    use(page.locator('#answers button'))
                expect(page.locator('#round')).to_have_text('第 1 / 2 轮')
                corrections.append({'grip':grip,'wrong_first':wrong_recto,'restored':[grip+1,grip+4]})
            assert not errors,errors
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            data[device]={'input':'touch' if device=='mobile' else 'keyboard','opened':expected,'swapped_and_repaired':corrections,'errors':errors}
            ctx.close()
        browser.close()
    server.shutdown()
    (out/'practice.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print('3 tracks × 8 predictions × 2 devices; wrong key/recto, packet length, last/reset and no overflow verified.')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=ROOT/'evidence');ap.add_argument('--chromium',default=shutil.which('chromium'))
    exercise(ap.parse_args())
