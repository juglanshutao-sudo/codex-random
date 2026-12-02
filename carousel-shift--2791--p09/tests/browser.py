"""Browser campaign, recovery, replay rejection, mobile touch and screenshot evidence."""
import argparse
import json
import shutil
import subprocess
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from tabs import verify_tabs

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--shots',type=Path,help='write evidence PNGs here')
parser.add_argument('--tabs-only',action='store_true')
args=parser.parse_args()
if args.shots: args.shots.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
oracle=json.loads(subprocess.check_output([sys.executable,str(ROOT/'tools/oracle.py')]))
def shot(page,name):
    if args.shots: page.screenshot(path=str(args.shots/name),full_page=True)
with sync_playwright() as p:
    executable=shutil.which('chromium') or None
    browser=p.chromium.launch(executable_path=executable,args=['--no-sandbox'])
    print("Browser",browser.version)
    verify_tabs(browser,url)
    if args.tabs_only:
        browser.close()
        sys.exit(0)
    page=browser.new_page(viewport={'width':1280,'height':900},reduced_motion="reduce")
    errors=[]
    page.on("pageerror",lambda err: errors.append(str(err)))
    page.goto(url)
    expect(page.locator('#levelname')).to_have_text('首件托运')
    shot(page,'desktop.png')
    page.locator('#guide').click()
    expect(page.get_by_role('dialog')).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator('[data-op=T]')).to_be_disabled()
    expect(page.locator('#transferState')).to_contain_text('没有行李')
    page.keyboard.press("3")
    expect(page.locator('#notice')).to_contain_text('没有行李')
    expect(page.locator('#clock')).to_have_text('第 01 拍')
    for _ in range(5): page.keyboard.press("4")
    expect(page.locator('#endtitle')).to_have_text('行李逾期')
    page.locator('#undo').click()
    expect(page.locator('#result')).to_be_hidden()
    page.locator('#hint').click()
    expect(page.locator('#notice')).to_contain_text('赶不上期限')
    page.locator('#reset').click()
    page.keyboard.press("1")
    page.reload()
    expect(page.locator('[data-op=T]')).to_be_enabled()
    expect(page.locator('#transferState')).to_contain_text('可移交')
    expect(page.locator('#clock')).to_have_text('第 02 拍')
    page.locator('#reset').click()
    print("Illegal transfer, deadline loss, undo, unreachable hint and reload recovery passed")
    for i,(level,data) in enumerate(oracle.items()):
        for op in data['route']: page.locator(f'[data-op="{op}"]').click()
        expect(page.locator('#endtitle')).to_contain_text('完成' if level=='06' else '已签收')
        expect(page.locator('#enddetail')).to_contain_text(f"最短 {data['minimum']} 拍")
        if level=='06':
            expect(page.locator('#clock')).to_contain_text('末班完成')
            shot(page,'final.png')
        page.locator('#replays').click()
        expect(page.locator('#code')).to_have_value(f"CS1/{level}/"+data['route'])
        for _ in data['route']: page.locator('#nextframe').click()
        expect(page.locator('#frame')).to_contain_text('全部签收')
        page.locator('#prevframe').click()
        expect(page.locator('#frame')).to_contain_text('调度中')
        page.locator('#code').fill('CS1/01/T')
        page.locator('#loadcode').click()
        expect(page.locator('#replayerror')).to_contain_text('无效')
        page.locator('#close').click()
        page.locator('#next').click()
        print(f"Shift {level}: all {data['minimum']} actions, victory, frame-by-frame replay and invalid record passed")
    page.reload()
    expect(page.locator('#saved')).to_contain_text('6/6')
    mobile=browser.new_page(viewport={'width':375,'height':812},is_mobile=True,has_touch=True,device_scale_factor=1)
    mobile.on("pageerror",lambda err: errors.append(str(err)))
    mobile.goto(url)
    mobile.locator('#chapter').select_option('5')
    expect(mobile.locator('#levelname')).to_have_text('末班交运')
    shot(mobile,'mobile.png')
    assert mobile.locator('#schedule').bounding_box()['y']<mobile.locator('.controls').bounding_box()['y']<812
    for op in oracle['06']['route']:mobile.locator(f'[data-op="{op}"]').tap()
    expect(mobile.locator('#endtitle')).to_have_text('末班交运完成')
    assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors,errors
    print("Mobile 375x812 touch finale, no horizontal overflow; six completed records persisted; no browser errors")
    browser.close()
server.shutdown()
