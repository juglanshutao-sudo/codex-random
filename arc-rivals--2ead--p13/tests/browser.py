"""Real desktop and touch flows. Run with Python Playwright and system Chromium."""
import json, os, threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
out=Path(os.environ.get('ARC_SCREEN_DIR',root/'evidence'/'current'))
out.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
checks=[]
errors=[]
def verify(msg):
    checks.append(msg)
def setup(page,opening='blank',mode='local',seat=0):
    page.locator('#setupOpen').click()
    page.locator(f'input[name=opening][value={opening}]').check()
    page.locator(f'input[name=mode][value={mode}]').check()
    if mode=='cpu': page.locator('#side').select_option(str(seat))
    page.locator('#newForm .primary').click()
def play(page,pair,touch=False):
    use='tap' if touch else 'click'
    for h in pair: getattr(page.locator(f'#hole{h}'),use)()
    getattr(page.locator('#commit'),use)()
def screenshot(pg,name):
    pg.evaluate('document.fonts.ready')
    pg.screenshot(path=out/name,animations='disabled')
def attach(pg):
    pg.on('pageerror',lambda e: errors.append(str(e)))
    pg.on('requestfailed',lambda r:errors.append(r.url))
    pg.on('response',lambda r:errors.append(f'{r.status} {r.url}') if r.status>=400 else None)
url=f'http://127.0.0.1:{server.server_port}/'
if __name__=='__main__':
 try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--disable-dev-shm-usage'])
        ctxt=browser.new_context(viewport={'width':1280,'height':800})
        page=ctxt.new_page();attach(page);page.goto(url)
        expect(page.locator('#count')).to_have_text('2 / 4 针')
        screenshot(page,'desktop.png')
        page.locator('#rulesOpen').focus();page.keyboard.press('Enter')
        expect(page.locator('#rules')).to_be_visible();page.keyboard.press('Escape')
        setup(page,'gift')
        page.locator('#hole2').focus();page.keyboard.press('Enter');page.locator('#hole8').click()
        expect(page.locator('#effect')).to_contain_text('过线 +1')
        page.locator('#analysis').click();expect(page.locator('#forecastText')).to_contain_text('和棋')
        for _ in range(3):page.locator('#fnext').click()
        expect(page.locator('#forecastText')).to_contain_text('2 ∶ 2');page.keyboard.press('Escape')
        page.locator('#clear').click()
        for h in [4,5]:page.locator(f'#hole{h}').click()
        page.locator('#analysis').click()
        expect(page.locator('#forecastText')).to_contain_text('过线手胜 1 分');page.keyboard.press('Escape')
        verify('Keyboard-confirmed 2–8 gives cross one immediately, yielded optimal 2–2 after three forecast steps. 4–5 loses by one.')
        setup(page,'ending');play(page,[5,7]);play(page,[6,8])
        expect(page.locator('#turn')).to_contain_text('过线手胜 1 分')
        assert page.locator('#pairs li').count()==6 and page.locator('#audit').get_attribute('open') is not None
        page.reload();expect(page.locator('#turn')).to_contain_text('过线手胜 1 分')
        screenshot(page,'desktop-final.png')
        page.locator('#replayBack').click();expect(page.locator('#count')).to_have_text('0 / 4 针')
        page.locator('#next').click();page.locator('#next').click();expect(page.locator('#count')).to_have_text('2 / 4 针')
        page.locator('#prev').click();page.locator('#return').click();expect(page.locator('#count')).to_have_text('4 / 4 针')
        page.locator('#commit').click();expect(page.locator('#turn')).to_contain_text('乙 · 过线手')
        play(page,[5,8]);play(page,[6,7]);expect(page.locator('#result')).to_contain_text('甲 +2 / 乙 -2')
        page.locator('#timeline button').nth(1).click();page.locator('#branch').click()
        play(page,[5,6]);play(page,[7,8]);expect(page.locator('#turn')).to_contain_text('和棋')
        verify('All three teaching outcomes reached. Six scored relations, reload, step back/forward, return, branch, exchanged-seat total +2/-2.')
        setup(page,'blank','cpu',1);expect(page.locator('#count')).to_have_text('1 / 4 针')
        for _ in range(2):
            free=page.locator('.hole:not(:disabled)')
            free.nth(0).click();free.nth(1).click();page.locator('#commit').click()
            expected='3 / 4 针' if _==0 else '4 / 4 针'
            expect(page.locator('#count')).to_have_text(expected)
        expect(page.locator('#result')).not_to_be_empty()
        verify('Solo as nesting played computer opening and response from an empty board to terminal.')
        setup(page,'ending','cpu',0);play(page,[5,7]);expect(page.locator('#count')).to_have_text('4 / 4 针')
        assert page.locator('#audit').get_attribute('open') is not None
        verify('Computer placed last forced stitch and exposed terminal audit.')
        page.evaluate("localStorage.setItem('arc-rivals-game.v1','{broken')");page.reload()
        expect(page.locator('#saveNote')).to_contain_text('无法读取上局')
        verify('Malformed save recovered with visible notice.')
        m=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
        phone=m.new_page();attach(phone);phone.goto(url)
        for h in [4,6]:phone.locator(f'#hole{h}').tap()
        expect(phone.locator('#effect')).to_contain_text('套线 +1')
        screenshot(phone,'mobile.png')
        phone.locator('#commit').tap();play(phone,[5,7],True)
        expect(phone.locator('#turn')).to_contain_text('和棋')
        assert phone.evaluate('document.documentElement.scrollWidth<=innerWidth')
        verify('390×844 touch preview and full four-stitch game end 2–2, zero horizontal overflow.')
        browser.close()
    assert not errors,errors
    print(json.dumps({'browser':'Chromium','desktop':[1280,800],'mobile':[390,844],'checks':checks,'pageErrors':errors},ensure_ascii=False,indent=2))
 finally:
    server.shutdown()
