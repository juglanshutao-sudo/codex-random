"""Offline entry, pointer and keyboard, reload, imported replay, small screen."""
from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--screenshots', type=Path)
args=p.parse_args()
if args.screenshots: args.screenshots.mkdir(parents=True,exist_ok=True)
def capture(page,name):
    if args.screenshots: page.screenshot(path=str(args.screenshots/(name+'.png')),full_page=False)
def open_game(page):
    # Hermetic static origin. Managed Chromium blocks file:// navigation.
    def serve(route):
        name=route.request.url.rsplit('/',1)[-1]
        if name not in ('index.html','style.css','engine.js','records.js','app.js'):
            return route.abort()
        return route.fulfill(path=ROOT/name)
    page.route('https://pivot.test/**',serve)
    page.goto('https://pivot.test/index.html')
def cell(page,i): return page.locator('.square').nth(i)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    desktop=browser.new_page(viewport={'width':1260,'height':900},device_scale_factor=1)
    errors=[]
    desktop.on('pageerror',lambda e:errors.append(str(e)))
    open_game(desktop)
    expect(desktop.locator('#turn')).to_have_text('轮到横方')
    desktop.evaluate('document.fonts.ready')
    capture(desktop,'desktop')
    desktop.locator('#hint').click()
    expect(desktop.locator('#response')).to_contain_text('终局搜索 · 轴 B3 → B4')
    cell(desktop,11).focus()
    desktop.keyboard.press('Enter')
    assert desktop.locator('.target').count()==2
    desktop.keyboard.press('Escape')
    assert desktop.locator('.target').count()==0
    desktop.keyboard.press('Enter')
    desktop.keyboard.press('ArrowDown')
    desktop.keyboard.press('Enter')
    expect(desktop.locator('#recordcount')).to_contain_text('2 / 2')
    expect(desktop.locator('#humanpin')).to_have_text('已用')
    desktop.reload()
    expect(desktop.locator('#recordcount')).to_contain_text('2 / 2')
    for a,b in ((12,13),(20,21)):
        cell(desktop,a).click();cell(desktop,b).click()
        expect(desktop.locator('#turn')).not_to_have_text('机器思考中')
    expect(desktop.locator('#turn')).to_have_text('终局 · 横方胜')
    desktop.locator('#export').click()
    raw=desktop.locator('#notation').input_value()
    desktop.locator('#close').click()
    desktop.locator('#stage').select_option('open')
    desktop.locator('#hint').click()
    expect(desktop.locator('#response')).to_contain_text('机动性估计')
    desktop.locator('#import').click()
    desktop.locator('#notation').fill('hi')
    desktop.locator('#read').click()
    expect(desktop.locator('#filemsg')).to_contain_text('JSON')
    desktop.locator('#notation').fill(raw)
    desktop.locator('#read').click()
    for _ in range(5): desktop.locator('#next').click()
    expect(desktop.locator('#turn')).to_have_text('终局 · 横方胜')
    desktop.locator('#prev').click()
    expect(desktop.locator('#recordcount')).to_contain_text('4 / 5')
    desktop.locator('#live').click()
    expect(desktop.locator('#desk-title')).to_have_text('空盘对弈')
    assert not errors,errors
    phone=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    open_game(phone)
    phone.locator('#stage').select_option('last')
    expect(phone.locator('#guide')).to_contain_text('已无横向空位')
    cell(phone,14).tap()
    phone.evaluate('window.scrollTo(0,0)')
    assert phone.locator('.target').count()==2
    assert phone.evaluate('document.documentElement.scrollWidth<=innerWidth')
    capture(phone,'mobile')
    cell(phone,9).tap()
    expect(phone.locator('#humanpin')).to_have_text('已用')
    print('PASS: desktop keyboard + pointer finish, exact/heuristic hints, reload, invalid/imported replay, mobile tap-only pivot, no horizontal overflow, no desktop JS errors.')
    browser.close()
