"""Run real Chromium interactions. Launch from any directory; output paths are explicit."""
import argparse, functools, json, os, shutil, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
def run(out):
    out.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url='http://127.0.0.1:'+str(server.server_port)
    steps=json.loads((ROOT/'demo/solutions.json').read_text())
    errors=[];events=[]
    with sync_playwright() as api:
        exe=os.environ.get('CHROMIUM') or shutil.which('chromium') or shutil.which('chromium-browser')
        browser=api.chromium.launch(executable_path=exe,args=['--no-sandbox'])
        desk=browser.new_page(viewport={'width':1280,'height':900},device_scale_factor=1)
        desk.on('pageerror',lambda e:errors.append(str(e)))
        desk.goto(url);desk.locator('[data-ball="1"]').wait_for()
        desk.screenshot(path=out/'desktop.png',animations='disabled')
        desk.get_by_role('button',name='球场手册').click()
        assert desk.locator('#manual').is_visible()
        desk.keyboard.press('Escape');assert not desk.locator('#manual').is_visible()
        for i,route in enumerate(steps):
            desk.locator(f'[data-i="{i}"]').click()
            for turn,a in enumerate(route):
                if a['kind']=='hit':desk.locator(f'[data-ball="{a["ball"]}"]').click()
                elif a['kind']=='split':
                    desk.locator('#dest-blue').select_option(str(a['blue']))
                    desk.locator('#dest-other').select_option(str(a['other']))
                    desk.locator('#split').click()
                else:desk.locator('#gate').click()
                if i==1 and turn==2:
                    old=desk.locator('#history').inner_text();desk.reload()
                    assert desk.locator('#history').inner_text()==old
            assert desk.locator('#phase-label').inner_text()=='通关'
            desk.locator('#review').click()
            for a in route:desk.locator('#next').click()
            assert desk.locator('#next').is_disabled()
            assert ('已过 '+str(2 if i<2 else 4)+' 门') in desk.locator('#frame').inner_text()
            desk.locator('#prev').click();desk.keyboard.press('Escape')
            events.append({'course':i+1,'cleared':True,'played':len(route),'replay':'walked to last stroke'})
        assert '巡回赛全通' in desk.locator('#controls').inner_text()
        desk.locator('[data-i="1"]').click();desk.on('dialog',lambda d:d.accept());desk.locator('#reset').click()
        desk.locator('[data-ball="1"]').click();desk.locator('#dest-blue').select_option('39');desk.locator('#dest-other').select_option('11');desk.locator('#split').click();desk.locator('#gate').click()
        assert '首个断连原因' in desk.locator('#controls').inner_text()
        desk.locator('#undo').click();assert desk.locator('#gate').is_enabled()
        desk.locator('#undo').click();assert desk.locator('#split').is_disabled()
        desk.locator('#end').click();assert '主动交棒' in desk.locator('#controls').inner_text()
        desk.evaluate("localStorage.setItem('pioneer-lawn.v1','bad json')");desk.reload()
        assert '无法读取' in desk.locator('#message').inner_text()
        phone=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
        phone.goto(url);phone.locator('#lawn').wait_for()
        for p in [38,39,47]:
            box=phone.locator('#lawn').bounding_box()
            x=box['x']+box['width']*(74+p%9*79)/780
            y=box['y']+box['height']*(64+p//9*58)/480
            phone.touchscreen.tap(x,y)
        assert phone.locator('#split').is_enabled()
        assert phone.evaluate('document.documentElement.scrollWidth <= innerWidth')
        phone.screenshot(path=out/'mobile.png',animations='disabled')
        phone.locator('#split').click()
        phone.reload();assert phone.locator('#gate').is_enabled()
        phone.locator('#gate').click()
        phone.keyboard.press('Tab')
        assert not errors,errors
        events.append({'mobile':'selected roquet and both destinations by tapping field; reloaded and ran hoop','overflow':False,'pageErrors':errors,'chromium':browser.version})
        browser.close()
    server.shutdown()
    print(json.dumps(events,ensure_ascii=False,indent=2))
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    run(args.out)
