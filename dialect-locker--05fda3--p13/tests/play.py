"""Exercise only user-visible controls, with a local static server and Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'evidence' / 'v3'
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
    def select_evidence(i): click('[data-evidence="'+i+'"]')
    def certify(best, redundant):
        says('装订最小证据页')
        assert p.locator('[data-evidence="p2"]').count()==0
        act('certify');says('证据不足');says('另有')
        p.locator('.space summary').click();says('仅在 a 前');p.locator('.space summary').click()
        select_evidence(best[0])
        p.reload()
        assert p.locator('[data-evidence="'+best[0]+'"]').get_attribute('aria-pressed')=='true'
        act('certify');says('证据不足')
        select_evidence(best[1]);select_evidence(redundant)
        act('certify');says('证据充分，仍可缩短');says('最少 2 张')
        if capture and best[1]=='w1':
            p.locator('.proof-group').first.evaluate('(el)=>el.scrollIntoView({block:"start"})')
            snap('proof-desktop' if width>500 else 'proof-narrow')
        select_evidence(redundant);act('certify');says('已归档');says('最小充分证据 · 2 张')
        p.locator('.proof-receipt summary').click()
        says('取走');says('个解释成立')
        p.locator('.proof-receipt summary').click()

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
        note=p.locator('.ledger-note')
        assert 'p → t' in note.inner_text() and 'tum' in note.inner_text() and 'pum' in note.inner_text()
        assert note.bounding_box()['y']+note.bounding_box()['height'] <= height
        p.locator('.ledger-table tbody tr').nth(4).evaluate('(el)=>el.scrollIntoView({block:"start"})')
        assert 0<=note.bounding_box()['y']<2
        click('.jumps a[href="#work"]')
        click('#work a[href="#ledger"]')
        assert p.locator('#ledger').bounding_box()['y'] < height
        click('#ledger a[href="#work"]')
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
    p.locator('#word').fill(' PUM ');p.locator('#word').press('Enter');certify(['r0' if width>500 else 'r6','p1'],'p0')
    print(f'{width}x{height} key: wildcard -> pan contradiction; tum contradicted; invalid, wrong and normalized correct seal all handled')
    act('next');click('[data-choice="i"]');act('rule')
    choose('kim');act('roots');says('还有一种');choose('gim');act('roots');says('拆哪一份补证')
    assert not p.locator('.diagnostic').count() and 'gan' not in p.locator('.slips').inner_text()
    click('[data-witness="0"]');says('还需要另一份补证')
    assert not p.locator('.diagnostic').count()
    click('[data-file="key"]');says('已归档')
    click('[data-file="shuttle"]');p.reload();says('kan')
    click('[data-witness="2"]');says('还需要另一份补证')
    click('[data-witness="1"]');says('据补证重选祖形');says('gan')
    assert p.locator('.diagnostic').count()==1
    assert '芦汊梭芯单' in p.locator('.diagnostic').inner_text()
    assert p.locator('.diagnostic u').all_text_contents()==['k','g']
    if capture and width < 500:
        p.locator('#work').evaluate('(node)=>node.scrollIntoView({block:"start"})')
        snap('narrow-witness')
    choose('kim');act('roots');says('应读 kan');choose('kim');choose('gim')
    act('roots');p.locator('#word').fill('gim');p.locator('#word').press('Enter');certify(['r5','w1'],'w0')
    print(f'{width}x{height} shuttle: both plausible -> north accessory + copy still ambiguous -> reed gan excludes kim -> gim sealed')
    act('next');click('[data-choice="u"]');act('rule')
    choose('sun');choose('zun');act('roots');says('预测盐湾')
    p.locator('#word').fill('sun');p.locator('#word').press('Enter');certify(['r3','r1' if width>500 else 'r5'],'p1')
    says('*sun');says('*zun')
    assert p.locator('.derivations tbody tr').count()==2
    assert p.locator('.derivations td').all_text_contents()==['sun']*6
    p.locator('.derivations summary').click();says('声母 s 保留');p.locator('.derivations summary').click()
    assert '3 / 3' in p.locator('#progress').inner_text()
    if capture and width>500:
        p.evaluate('window.scrollTo(0,0)');snap('desktop-receipt')
    p.reload();says('已归档');act('reset');says('芦汊何时变读')
    assert '2 / 3' in p.locator('#progress').inner_text()
    assert p.evaluate('document.documentElement.scrollWidth')==width
    assert not errors, errors
    print(f'{width}x{height} weight: two roots, one prediction; three archives survive reload; case-only reset confirmed; browser errors {errors}')
    # Start with only the V1 archive, as on a first launch after upgrading.
    p.evaluate('''localStorage.clear(); localStorage.setItem("dialect-locker-v1",JSON.stringify({file:"key",pages:{key:{stage:"done",choice:"i",selected:["pum"],opened:[],word:"pum"}}}))''')
    p.reload();says('补装最小证据页');act('append');says('装订最小证据页')
    assert '1 / 3' in p.locator('#progress').inner_text()
    select_evidence('r2');select_evidence('p1');act('certify');says('已归档')
    assert '1 / 3' in p.locator('#progress').inner_text()
    print(f'{width}x{height} proofs: insufficient + redundant + minimum 2 + deletion witness on every file; saved drafts and V1 archive supplementation verified')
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
