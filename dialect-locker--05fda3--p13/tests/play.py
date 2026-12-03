"""Exercise only user-visible controls, with a local static server and Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'evidence'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def run(browser, url, width, height, capture):
    context = browser.new_context(viewport={'width':width,'height':height}, device_scale_factor=1,
                                  is_mobile=width < 500, has_touch=width < 500, reduced_motion='reduce')
    p = context.new_page()
    errors = []
    p.on('pageerror', lambda ex: errors.append(str(ex)))
    p.goto(url)
    p.evaluate('document.fonts.ready')
    def click(sel): p.locator(sel).click()
    def act(name): click('[data-act="'+name+'"]')
    def says(s): assert s in p.locator('#work').inner_text(), (s,p.locator('#work').inner_text())
    def choose(r): click('[data-root="'+r+'"]')
    def snap(name):
        p.screenshot(path=str(OUT / (name+'.jpg')), quality=87)
    assert p.locator('tbody tr').count()==8
    assert p.evaluate('document.documentElement.scrollWidth')==width
    if capture: snap('desktop' if width>500 else 'narrow')
    click('#guide-open')
    assert p.locator('dialog').is_visible()
    p.keyboard.press('Escape')
    assert not p.locator('dialog').is_visible()
    if width<500:
        click('a[href="#work"]')
        rect = p.locator('[data-act="rule"]').bounding_box()
        assert 0 <= rect['y'] and rect['y']+rect['height'] <= height, rect
        print(f'{width}x{height} jump: primary control visible at y={rect["y"]:.0f}', flush=True)
    act('rule'); says('先选一个')
    click('[data-choice="*"]');act('rule');says('系船钉');says('应为 tan')
    click('[data-choice="i"]');act('rule');says('哪些祖形')
    choose('tum');act('roots');says('词牌实录 pum');choose('tum');choose('pum')
    act('roots');says('预测盐湾')
    p.locator('#word').fill('1!');p.locator('#word').press('Enter');says('拉丁字母')
    p.locator('#word').fill('tum');p.locator('#word').press('Enter');says('与封签不符')
    p.locator('#word').fill(' PUM ');p.locator('#word').press('Enter');says('已归档')
    print(f'{width}x{height} key: wildcard -> pan contradiction; tum contradicted; invalid, wrong and normalized correct seal all handled')
    act('next');click('[data-choice="i"]');act('rule')
    choose('kim');act('roots');says('还有一种');choose('gim');act('roots');says('拆哪一份补证')
    click('[data-witness="0"]');says('还需要另一份补证')
    click('[data-file="key"]');says('已归档')
    click('[data-file="shuttle"]');p.reload();says('kan')
    click('[data-witness="2"]');says('还需要另一份补证')
    click('[data-witness="1"]');says('据补证重选祖形');says('gan')
    if capture and width < 500:
        p.locator('#work').evaluate('(node)=>node.scrollIntoView({block:"start"})')
        snap('narrow-witness')
    choose('kim');act('roots');says('应读 kan');choose('kim');choose('gim')
    act('roots');p.locator('#word').fill('gim');p.locator('#word').press('Enter');says('已归档')
    print(f'{width}x{height} shuttle: both plausible -> north accessory + copy still ambiguous -> reed gan excludes kim -> gim sealed')
    act('next');click('[data-choice="u"]');act('rule')
    choose('sun');choose('zun');act('roots');says('预测盐湾')
    p.locator('#word').fill('sun');p.locator('#word').press('Enter');says('已归档')
    says('*sun');says('*zun')
    assert '3 / 3' in p.locator('#progress').inner_text()
    if capture and width>500:
        p.evaluate('window.scrollTo(0,0)');snap('desktop-receipt')
    p.reload();says('已归档');act('reset');says('芦汊何时变读')
    assert '2 / 3' in p.locator('#progress').inner_text()
    assert p.evaluate('document.documentElement.scrollWidth')==width
    assert not errors, errors
    print(f'{width}x{height} weight: two roots, one prediction; three archives survive reload; case-only reset confirmed; browser errors {errors}')
    context.close()

if __name__=='__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadingHTTPServer(('127.0.0.1',0), partial(Quiet,directory=ROOT)) as host:
        Thread(target=host.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
                print('Chromium',browser.version)
                for width,height in [(1280,900),(390,844)]:
                    run(browser, f'http://127.0.0.1:{host.server_port}/',width,height,True)
                offline=browser.new_context(viewport={'width':320,'height':680})
                page=offline.new_page()
                page.add_init_script('Object.defineProperty(window,"localStorage",{get(){throw new Error("blocked")}})')
                resources=[]
                page.on('request',lambda req:resources.append(req.url))
                page.goto(f'http://127.0.0.1:{host.server_port}/', wait_until='networkidle')
                assert all(url.startswith(f'http://127.0.0.1:{host.server_port}/') for url in resources)
                offline.set_offline(True)
                assert page.locator('tbody tr').count()==8
                assert page.locator('.specimen img').evaluate('img => img.naturalWidth > 0')
                assert page.evaluate('document.documentElement.scrollWidth')==320
                page.locator('[data-choice="i"]').click()
                page.locator('[data-act="rule"]').click()
                assert '哪些祖形' in page.locator('#work').inner_text()
                print('320x680 loopback-only resources: local illustration loaded, then network disabled; storage blocked, rule submitted, no horizontal overflow')
                offline.close()
                browser.close()
        finally: host.shutdown()
