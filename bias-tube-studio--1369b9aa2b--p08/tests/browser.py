"""Serve the studio on loopback. Optional directory receives the actual screen captures and PDF."""
import argparse
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import shutil
from playwright.sync_api import sync_playwright
from persistence import check as check_persistence

parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path)
parser.add_argument('--chromium',default=shutil.which('chromium'))
args=parser.parse_args()
if args.out: args.out.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,fmt,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=root.parent))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/{root.name}/index.html'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=args.chromium,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1200,'height':930},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda exc:errors.append(str(exc)))
    page.goto(url)
    page.evaluate('document.fonts.ready')
    def txt(id): return page.locator('#'+id).inner_text()
    assert txt('count')=='5 行' and '121.976' in txt('budget')
    if args.out: page.screenshot(path=args.out/'desktop.png')
    page.locator('#next').focus();page.keyboard.press('Enter')
    assert '当前布行 2' in txt('current')
    page.locator('#offset').fill('2')
    assert '2 条' in txt('verdict') and len(page.locator('#pins tr').all())==4
    page.locator('#path').select_option('1');page.locator('#next').click()
    assert '当前布行 4' in txt('current')
    page.locator('#offset').fill('-2')
    assert '2 条' in txt('verdict')
    page.locator('#offset').fill('0')
    assert '5 个闭环' in txt('verdict')
    page.locator('#offset').fill('5')
    assert '无重叠' in txt('verdict')
    for field,value in [('width','0'),('side','1'),('offset','0.3'),('seam',''),('width','50')]:
        page.locator('#reset').click()
        page.locator('#'+field).fill(value)
        assert page.locator('#error').is_visible() and page.locator('#print').is_disabled()
    page.locator('#reset').click()
    page.locator('#unit').select_option('cm')
    assert page.locator('#side').input_value()=='45.72' and txt('count')=='5 行'
    page.locator('#unit').select_option('in')
    assert '121.976' in txt('budget')
    page.reload()
    assert '一条' in txt('verdict')
    page.evaluate('window.print=()=>window.askedForPrint=true')
    page.locator('#print').click()
    assert page.evaluate('window.askedForPrint')
    with page.expect_download() as ruler_download:
        page.locator('#ruler').click()
    import tempfile
    with tempfile.TemporaryDirectory() as directory:
        target=Path(directory)/'scale.pdf'
        ruler_download.value.save_as(target)
        assert target.read_bytes()==(root/'demo/satomi-ruler-a4.pdf').read_bytes()
    page.locator('#side').fill('20')
    page.locator('#width').fill('.2')
    assert page.locator('#ruler').is_disabled() and '8 mm' in txt('rulerspec')
    page.locator('#reset').click()
    if args.out:
        page.pdf(path=args.out/'plate.pdf',format='A4',print_background=True)
    mobile=browser.new_page(viewport={'width':375,'height':812},has_touch=True,is_mobile=True,device_scale_factor=1)
    mobile.goto(url)
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    if args.out: mobile.screenshot(path=args.out/'mobile.png',full_page=True)
    mobile.locator('#next').tap()
    assert '当前布行 2' in mobile.locator('#current').inner_text()
    check_persistence(page)
    if args.out:
        page.locator('#offset').fill('-2')
        page.locator('#unit').select_option('cm')
        page.locator('#path').select_option('1')
        page.locator('#next').click()
        page.locator('.transfer details').evaluate('(e)=>e.open=true')
        page.screenshot(path=args.out/'transfer.png',full_page=True)
        with page.expect_download() as design_download:
            page.locator('#export').click()
        design_download.value.save_as(args.out/'split-plan.json')
    assert not errors,errors
    browser.close()
    print('Desktop, narrow touch, keyboard trace, 5 invalid inputs, unit round trip, offset changes and print invocation passed.')
