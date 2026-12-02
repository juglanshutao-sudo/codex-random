"""通过 Playwright 与回环静态服务器实测；仅验收依赖 Python Playwright 与 Chromium。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, shutil, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
evidence=root/'evidence'
key='faultline.duel.session.v1'
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

def stored(page):
    return json.loads(page.evaluate('(key)=>localStorage.getItem(key)',key))
def save_shot(page,name):
    page.wait_for_timeout(220)
    page.screenshot(path=evidence/name,animations='disabled')
def check_width(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
def click_guide(page):
    page.locator('#rules').click()
    page.locator('#try').click()
    assert page.locator('.marker.selected').count()==1
def go_mode(page,mode,level=0):
    page.locator('#choose').click();page.locator('#level').select_option(str(level))
    page.locator('#mode').select_option(mode)
    page.locator('#setup button[type=submit]').click()
def finish_solo(page):
    for _ in range(18):
        if page.locator('#turn').inner_text()=='对局结束':return
        if page.locator('#hint').is_enabled():
            page.locator('#hint').click()
            page.locator('#commit').click()
        page.wait_for_timeout(600)
    raise AssertionError('对局尚未结束')

with sync_playwright() as pw, TemporaryDirectory(prefix='p10-browser-') as temp, ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(root))) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base='http://127.0.0.1:'+str(server.server_port)+'/'
    url=base
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--disable-dev-shm-usage','--disable-background-networking'])
    ctx=browser.new_context(viewport={'width':1440,'height':900},locale='zh-CN',accept_downloads=True)
    page=ctx.new_page();errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(url);check_width(page)
    assert page.locator('.marker.open').count()>1
    click_guide(page)
    page.locator('.marker.open').first.focus();page.keyboard.press('ArrowRight');page.keyboard.press('Enter')
    assert page.locator('.marker.selected').count()==1
    assert page.locator('#commit').is_enabled()
    save_shot(page,'v3-desktop.png')
    page.locator('#commit').focus();page.keyboard.press('Enter')
    page.wait_for_function('JSON.parse(localStorage.getItem("faultline.duel.session.v1")).moves.length===2')
    two=stored(page);assert len(two['moves'])==2
    assert page.locator('.piece').count()==4
    page.reload(); assert stored(page)==two and page.locator('#count').inner_text()=='共 2 手'
    save_shot(page,'v3-desktop-play.png')
    page.locator('#replays').click()
    with page.expect_download() as dl:page.locator('#export').click()
    downloaded=Path(temp)/'round.json';dl.value.save_as(downloaded)
    assert json.loads(downloaded.read_text())==two
    invalid=json.loads(downloaded.read_text());invalid['moves'].append(invalid['moves'][0])
    page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':json.dumps(invalid).encode()})
    page.wait_for_function('document.querySelector("#ioState").textContent.includes("非法切口")')
    assert two==stored(page)
    page.locator('#file').set_input_files(downloaded)
    page.wait_for_function('!document.querySelector("dialog").open')
    assert stored(page)==two
    page.locator('#review').click();assert page.locator('.piece').count()==2
    page.locator('#next').click();assert page.locator('.piece').count()==3
    page.locator('#prev').click();assert page.locator('.piece').count()==2
    page.locator('#next').click();page.locator('#next').click();assert page.locator('.piece').count()==4
    page.locator('#live').click();assert stored(page)==two
    finish_solo(page)
    assert '你获胜'==page.locator('#selection').inner_text()
    save_shot(page,'v3-result.png')
    page.locator('#commit').click();assert '潮汐台地' in page.locator('#site').inner_text()
    finish_solo(page);assert '你获胜'==page.locator('#selection').inner_text()
    page.locator('#commit').click();finish_solo(page)
    assert page.locator('#selection').inner_text()=='你获胜'
    assert page.evaluate('JSON.parse(localStorage.getItem("faultline.duel.campaign.v1")).length')==3
    ctx.close()
    mobile=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce',locale='zh-CN')
    p=mobile.new_page();p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(url);go_mode(p,'duo');check_width(p)
    p.locator('.marker.open').first.tap();p.locator('#commit').tap()
    assert len(stored(p)['moves'])==1 and '乙方' in p.locator('#turn').inner_text()
    p.locator('.marker.open').first.tap()
    assert p.locator('.piece').first.evaluate('(node)=>getComputedStyle(node).animationName')=='none'
    save_shot(p,'v3-mobile-play.png')
    p.locator('#commit').tap();assert len(stored(p)['moves'])==2
    for _ in range(16):
        if not p.locator('.marker.open').count():break
        p.locator('.marker.open').first.tap();p.locator('#commit').tap()
    assert p.locator('#turn').inner_text()=='对局结束'
    final=stored(p);p.reload();assert stored(p)==final
    for width in [320,360,768,1024]:
        p.set_viewport_size({'width':width,'height':800});check_width(p)
    assert not errors,errors
    print('回环 HTTP Chromium '+browser.version+'。桌面 1440×900：教程、键盘切割、AI、三关通关、刷新恢复、合法/非法棋谱与复盘通过。')
    print('触屏 390×844：同屏双人、真实 tap、终局、刷新、减少动态通过。320/360/768/1024 横向边界通过。JS 异常 0。')
    browser.close()
    server.shutdown()
