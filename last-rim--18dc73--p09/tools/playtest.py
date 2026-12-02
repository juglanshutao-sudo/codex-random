"""Exercise the public interface with mouse and touch. Supply --out to preserve screenshots."""
import argparse,json,shutil,threading
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
def run(out):
    root=json.loads((ROOT/'evidence/strategies.json').read_text())['chapters']
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/index.html'
    errors=[]
    def play(page,coord,dirs):
        page.locator('[data-coord="'+coord+'"]').click()
        for d in dirs:page.locator(f'[data-dir="{d}"]').click()
        page.locator('#commit').click()
    def wait_for_cpu(page):
        page.wait_for_function("!document.querySelector('#desk').innerText.includes('电脑正在读盘')")
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        desk=browser.new_context(viewport={'width':1280,'height':900})
        page=desk.new_page()
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        assert page.locator('.cell').count()==64 and page.locator('.cell.legal').count()==4
        assert page.locator('#commit').is_disabled()
        page.locator('#rulesBtn').click()
        assert page.get_by_role('dialog').is_visible()
        page.keyboard.press('Escape')
        # A1 flips eight discs on three rays, yet loses the exact endgame.
        line=next(r for r in root[0]['roots'] if r['move']=='A1')
        page.locator('[data-coord="A1"]').click()
        assert page.locator('#commit').is_disabled()
        page.locator('[data-dir="2"]').click()
        page.screenshot(path=out/'desktop.png')
        page.locator('#commit').click()
        wait_for_cpu(page)
        assert '实际' in page.locator('#feedback').inner_text()
        assert '少 18 子' in page.locator('[data-ply="0"]').inner_text()
        page.reload()
        assert page.locator('.move').count()==2
        page.locator('[data-ply="0"]').click()
        assert '+14' in page.locator('#feedback').inner_text()
        page.screenshot(path=out/'replay.png')
        page.locator('#commit').click()
        assert page.locator('.move').count()==0
        # Play a known six-ply line; directions here intentionally use a single prediction.
        for move in ['B8','A1','H7']:
            play(page,move,[0])
            wait_for_cpu(page)
        assert '本章胜出' in page.locator('#desk').inner_text()
        assert page.locator('#whiteScore').inner_text()=='39' and page.locator('#blackScore').inner_text()=='25'
        assert '跳过' in page.locator('#history').inner_text()
        page.screenshot(path=out/'terminal.png')
        page.locator('#commit').click()
        assert '第 1 手' in page.locator('#desk').inner_text()
        page.locator('#next').click()
        assert '第 2 手' in page.locator('#desk').inner_text()
        page.locator('#back').click()
        page.locator('#restart').click();page.locator('#confirmReset').click()
        assert page.locator('.move').count()==0
        page.evaluate("localStorage.setItem('last-rim.study.v1','broken')");page.reload()
        assert '无法读取' in page.locator('#storageNotice').inner_text()
        mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
        phone=mobile.new_page();phone.on('pageerror',lambda e:errors.append(str(e)))
        phone.goto(url);phone.locator('#chapBtn').tap();phone.locator('[data-ch="1"]').tap()
        assert phone.locator('#title').inner_text()=='沿边借步'
        phone.locator('[data-coord="C1"]').tap()
        for d in root[1]['roots'][0]['dirs']:phone.locator(f'[data-dir="{d}"]').tap()
        phone.evaluate('window.scrollTo(0,0)')
        phone.screenshot(path=out/'mobile.png',full_page=True)
        phone.locator('#commit').tap();wait_for_cpu(phone)
        assert '预测命中' in phone.locator('#feedback').inner_text()
        assert phone.evaluate('document.documentElement.scrollWidth===window.innerWidth')
        phone.reload();assert phone.locator('.move').count()==2
        phone.locator('#chapBtn').tap();phone.locator('[data-ch="2"]').tap()
        play(phone,'H2',[0]);wait_for_cpu(phone)
        assert '少 25 子' in phone.locator('[data-ply="0"]').inner_text()
        phone.locator('#chapBtn').tap();phone.locator('[data-ch="1"]').tap()
        assert phone.locator('.move').count()==2
        version=browser.version;browser.close()
    server.shutdown()
    assert not errors,errors
    return {'browser':version,'desktop':[1280,900],'touch':[390,844],'terminal':{'white':39,'black':25},
            'firstChapterMistake':{'move':'A1','flips':line['flips'],'loss':18},'thirdChapterLoss':25,
            'checks':['legal move gating','direction gating','wrong and correct predictions','AI turn','forced pass','end and score','review navigation','retry from earlier turn','reset','per-chapter persistence','corrupt save recovery','mobile no overflow'],'pageErrors':errors}
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'evidence');args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    res=run(args.out);(args.out/'playtest.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(res,ensure_ascii=False))
