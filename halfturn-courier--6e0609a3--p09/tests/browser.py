"""Exercise the loaded page with actual keyboard and touch input; save viewport captures."""
import argparse, json, os, shutil, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from playwright.sync_api import sync_playwright, expect
from save_cases import check_saved_games

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--url',help='Use an existing local server; otherwise start a loopback server.')
parser.add_argument('--bundle',action='store_true',help='Exercise the HTML extracted from the offline ZIP')
parser.add_argument('--output',default=str(root/'evidence'))
args=parser.parse_args()
out=Path(args.output)
out.mkdir(parents=True,exist_ok=True)
witness=json.loads((root/'evidence/witnesses.json').read_text())
keys={'F':'ArrowUp','L':'ArrowLeft','R':'ArrowRight'}
if not args.url:
    serving=root
    entry='index.html'
    if args.bundle:
        tmp=TemporaryDirectory()
        serving=Path(tmp.name)
        entry='Halfturn-Courier.html'
        with ZipFile(root/'Halfturn-Courier.zip') as z:
            assert z.namelist()==[entry]
            (serving/entry).write_bytes(z.read(entry))
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    local=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=serving))
    threading.Thread(target=local.serve_forever,daemon=True).start()
    args.url='http://127.0.0.1:'+str(local.server_port)+'/'+entry
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    desktop=browser.new_context(viewport={'width':1340,'height':850},locale='zh-CN',device_scale_factor=1)
    page=desktop.new_page()
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(args.url)
    check_saved_games(page)
    expect(page.locator('#levelname')).to_have_text('接缝来信')
    page.screenshot(path=out/'desktop.png',animations='disabled')
    page.keyboard.press('ArrowLeft')
    page.keyboard.press('ArrowUp')
    expect(page.locator('#status')).to_contain_text('此路不通')
    expect(page.locator('#moves')).to_have_text('01 步')
    page.keyboard.press('z')
    page.keyboard.press('ArrowUp')
    page.keyboard.press('ArrowUp')
    expect(page.locator('#face')).to_have_text('◒ 反面朝上')
    expect(page.locator('#status')).to_contain_text('A 排 → C 排')
    expect(page.locator('#tasks .complete')).to_have_count(1)
    page.reload()
    expect(page.locator('#moves')).to_have_text('02 步')
    expect(page.locator('#face')).to_contain_text('反面')
    page.locator('#journal summary').click()
    page.locator('#replay').click()
    expect(page.locator('#moves')).to_have_text('00 步')
    expect(page.locator('#return')).to_be_hidden(timeout=4000)
    expect(page.locator('#moves')).to_have_text('02 步')
    page.locator('#restart').click()
    page.locator('#cancelreset').click()
    expect(page.locator('#moves')).to_have_text('02 步')
    page.locator('#restart').click()
    page.locator('#confirmreset').click()
    expect(page.locator('#moves')).to_have_text('00 步')
    page.locator('#hint').click()
    expect(page.locator('#status')).to_contain_text('还需 4 步')
    for i,level in enumerate(witness):
        expect(page.locator('#levelname')).to_have_text(level['name'])
        for a in level['actions']:page.keyboard.press(keys[a])
        expect(page.locator('#status')).to_contain_text('此封已妥投')
        expect(page.locator('#moves')).to_have_text(str(level['steps']).zfill(2)+' 步')
        if i==len(witness)-1:expect(page.locator('#status')).to_contain_text('五条邮路全部妥投')
        page.locator('#next').click()
    expect(page.locator('#dialogname')).to_contain_text('5 / 5')
    page.locator('[data-route="0"]').click()
    page.locator('#undo').click()
    expect(page.locator('#moves')).to_have_text('03 步')
    page.reload()
    expect(page.locator('#moves')).to_have_text('03 步')
    page.locator('#help').click()
    expect(page.locator('dialog')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.locator('dialog')).to_be_hidden()
    page.evaluate("localStorage.setItem('halfturn-courier.v1','{')")
    page.reload()
    expect(page.locator('#moves')).to_have_text('00 步')
    expect(page.locator('#status')).to_contain_text('未能读取')
    assert not errors, errors
    mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,locale='zh-CN',reduced_motion='reduce')
    phone=mobile.new_page()
    phone.on('pageerror',lambda e:errors.append(str(e)))
    phone.goto(args.url)
    for _ in range(2):phone.locator('[data-move="F"]').tap()
    expect(phone.locator('#face')).to_contain_text('反面')
    phone.screenshot(path=out/'mobile.png',animations='disabled')
    assert phone.evaluate('document.documentElement.scrollWidth<=innerWidth')
    for _ in range(2):phone.locator('[data-move="F"]').tap()
    phone.locator('#next').tap()
    expect(phone.locator('#levelname')).to_have_text('逆手巷')
    phone.locator('[data-move="F"]').tap()
    phone.locator('[data-move="L"]').tap()
    expect(phone.locator('#position')).to_contain_text('朝北')
    phone.locator('#undo').tap()
    expect(phone.locator('#moves')).to_have_text('01 步')
    phone.locator('#textmap summary').tap()
    expect(phone.locator('#maptext')).to_contain_text('闸门')
    phone.reload()
    expect(phone.locator('#moves')).to_have_text('01 步')
    assert not errors,errors
    print('Chromium '+browser.version+' | 1340×850 keyboard | 390×844 touch')
    print('Desktop: real keyboard block/undo, seam, stamp, persistent reload, replay, reset/cancel, live hint, all 5 deliveries, campaign ending, retained record, corrupt save fallback, help/escape passed.')
    print('Phone: real taps for forward, reverse-face turn, seam/stamp, delivery/advance, undo, accessible map, preserved reload passed. No horizontal overflow. No page errors.')
    browser.close()
