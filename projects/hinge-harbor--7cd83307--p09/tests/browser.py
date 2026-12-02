"""Run with installed Python Playwright and a Chromium executable."""
import json, os, shutil
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
root = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
entry = f'http://127.0.0.1:{server.server_port}/index.html'
def restrict(context):
    context.route('**/*',lambda route: route.continue_() if route.request.url.startswith(entry.rsplit('/',1)[0]+'/') else route.abort())
evidence = root/'evidence'
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    ctx = browser.new_context(viewport={'width':1280,'height':900},device_scale_factor=1)
    restrict(ctx)
    page = ctx.new_page()
    errors = []
    page.on('pageerror',lambda exc: errors.append(str(exc)))
    page.goto(entry)
    def status(fragment): expect(page.locator('#status')).to_contain_text(fragment)
    def count(n): expect(page.locator('#count')).to_have_text(str(n).zfill(2))
    def board(): return ''.join(page.locator('.crate-id').all_text_contents())
    expect(page.locator('h1')).to_have_text('Pilot Wharf')
    assert board()=='245163'
    page.screenshot(path=evidence/'desktop.png',full_page=True)
    page.locator('#plan').click()
    expect(page.locator('.plan-metric')).to_contain_text('2 to dock')
    expect(page.locator('#plan-0')).to_contain_text('Over limit by 1')
    page.locator('#plan-0').click()
    expect(page.locator('.plan-metric')).to_contain_text('5 to dock')
    count(0);page.locator('#plan-back').click()
    page.locator('#plan-1').click()
    expect(page.locator('.plan-grid')).to_have_text('253146')
    page.screenshot(path=evidence/'route-chart.png',full_page=True)
    page.keyboard.press('Escape');count(0)
    page.locator('#plan').click();page.locator('#plan-1').click();page.locator('#plan-0').click()
    expect(page.locator('.plan-metric')).to_contain_text('0 to dock')
    page.locator('#plan-apply').click();count(2);status('matched par')
    page.locator('#reset').click();count(0)
    page.get_by_role('button',name='Field guide').click()
    expect(page.get_by_role('dialog')).to_be_visible()
    page.keyboard.press('a'); count(0); page.keyboard.press('Escape')
    page.locator('#hint').click();status('hinge B')
    page.keyboard.press('b');count(1)
    first = board()
    page.reload();count(1);assert board()==first
    page.keyboard.press('z');count(0)
    page.get_by_role('button',name='Turn hinge B counterclockwise').click()
    page.keyboard.press('a');count(2);status('matched par')
    page.get_by_role('button',name='Replay best run').click();count(0)
    page.get_by_role('button',name='Next turn').click();assert board()==first
    page.get_by_role('button',name='Next turn').click();assert board()=='123456'
    expect(page.locator('#reset')).to_be_disabled()
    page.get_by_role('button',name='Previous').click();count(1)
    page.get_by_role('button',name='Exit replay').click();count(2);status('matched par')
    page.locator('#hint').click();expect(page.locator('h1')).to_have_text('Salt Steps')
    for _ in range(6):page.keyboard.press('a')
    count(6);status('limit reached');page.keyboard.press('b');count(6)
    page.get_by_role('button',name='Undo turn').click();count(5)
    page.get_by_role('button',name='Restart berth').click();count(0)
    paths=json.loads((evidence/'certificates.json').read_text())
    for i,proof in enumerate(paths):
        page.locator('#campaign').click()
        page.locator('.berths button').nth(i).click()
        if i==0:page.locator('#reset').click()
        for k in proof['certificate']:page.keyboard.press(k.lower())
        status('matched par')
        if i==7:
            page.evaluate('Promise.all(document.getAnimations().map(a=>a.finished))')
            assert board()=='12345678'
            page.screenshot(path=evidence/'deepwater-cleared.png',full_page=True)
    page.reload();status('matched par');expect(page.locator('#replay')).to_be_visible()
    page.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('hinge-harbor.v1','{')")
    page.reload();count(0);expect(page.locator('h1')).to_have_text('Pilot Wharf')
    # A stale tab on Pilot Wharf cannot overwrite the Salt Steps record.
    page.keyboard.press('b');page.keyboard.press('a')
    stale=ctx.new_page();stale.goto(entry)
    page.locator('#hint').click();page.keyboard.press('a')
    stale.keyboard.press('z')
    page.reload();expect(page.locator('h1')).to_have_text('Salt Steps');count(1)
    stale.reload();expect(stale.locator('h1')).to_have_text('Pilot Wharf')
    expect(stale.locator('#replay')).to_be_visible()
    stale.close()
    page.evaluate("""() => { localStorage.clear();sessionStorage.clear();
        localStorage.setItem('hinge-harbor.v1',JSON.stringify({berth:0,runs:{0:[1,0]},best:{}})); }""")
    page.reload();count(2);expect(page.locator('#replay')).to_be_visible()
    page.locator('#replay').click();page.locator('#reset').click();count(1)
    page.locator('#hint').click();count(2)
    ctx.close()
    mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,
                               device_scale_factor=1,reduced_motion='reduce')
    restrict(mobile)
    mp=mobile.new_page();mp.goto(entry)
    mp.screenshot(path=evidence/'mobile.png',full_page=True)
    mp.locator('#plan').tap()
    mp.locator('#plan-1').tap()
    mp.screenshot(path=evidence/'mobile-route.png',full_page=True)
    expect(mp.locator('.plan-metric')).to_contain_text('1 to dock')
    mp.locator('#close').tap()
    mp.get_by_role('button',name='Turn hinge B counterclockwise').tap()
    mp.get_by_role('button',name='Turn hinge A clockwise').tap()
    expect(mp.locator('#status')).to_contain_text('matched par')
    mp.locator('#campaign').tap();mp.locator('.berths button').nth(6).tap()
    assert mp.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert all(n>=44 for n in mp.locator('.hinge').evaluate_all('(els)=>els.map(e=>e.getBoundingClientRect().width)'))
    mp.locator('[data-port="2"]').tap()
    expect(mp.locator('#count')).to_have_text('01')
    assert mp.evaluate('document.getAnimations().length')==0
    mp.set_viewport_size({'width':320,'height':620})
    mp.locator('#plan').tap()
    expect(mp.locator('#plan-2')).to_be_visible()
    assert mp.evaluate('document.documentElement.scrollWidth <= innerWidth')
    mp.locator('#plan-2').tap();mp.locator('#plan-apply').tap()
    expect(mp.locator('#count')).to_have_text('02')
    assert not errors,errors
    print('PASS: local-only HTTP entry, hint, keyboard/touch, reload, undo/restart, budget, all 8 certificates, best replay, corrupt save, mobile overflow/reduced motion, two-tab restore, best reconstruction, strategy preview/back/apply/cancel, and 320px three-hinge planning.')
    browser.close()
