"""Exercise the full game through its HTTP entry. Capture screenshots on request."""
import json, os, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[1]
evidence=base/"evidence"
cert=json.loads((evidence/"v0-certificate.json").read_text())
def ready(page):
    page.locator('main[aria-busy="false"]').wait_for(timeout=5000)
def check(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.locator('.specimen').evaluate_all("imgs=>imgs.every(i=>i.complete&&i.naturalWidth>0)")
def run(page, seq):
    for cmd in seq:
        page.locator(f'[data-choice="{cmd}"]').click()
        page.locator('#advance').click()
        ready(page)
def snap(page,name):
    if os.getenv("CAPTURE_GAME_SCREENSHOTS") == "1":
        page.screenshot(path=str(evidence/name),full_page=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass
server=ThreadingHTTPServer(("127.0.0.1",3709),partial(QuietHandler,directory=str(base)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url="http://127.0.0.1:3709/index.html"
with sync_playwright() as play:
    b=play.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH","/usr/bin/chromium"),args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1340,'height':880},device_scale_factor=1)
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url)
    ready(page)
    page.locator('[data-choice="2"]').focus()
    page.keyboard.press('Enter')
    ready(page)
    assert page.locator('#forecast').inner_text()=='预估 · 本拍无玻璃破裂'
    page.locator('#advance').focus()
    page.keyboard.press('Enter')
    ready(page)
    assert '2 / 4' in page.locator('#pulse').inner_text()
    page.reload()
    ready(page)
    assert '2 / 4' in page.locator('#pulse').inner_text()
    page.locator('#undo').click()
    ready(page)
    assert page.locator('[data-choice="2"]').get_attribute('aria-pressed')=='true'
    check(page);page.locator('h1').click();snap(page,'v2-desktop.png')
    page.locator('[data-choice="0"]').click()
    page.locator('#advance').click()
    ready(page)
    assert '应力破裂' in page.locator('#pulse').inner_text()
    assert 'B 应力 6 超过上限 4' in page.locator('#forecast').inner_text()
    page.locator('#advance').click()
    ready(page)
    assert '1 / 4' in page.locator('#pulse').inner_text()
    run(page,cert[0]['first']['hot']['path'])
    assert '出窑超温' in page.locator('#pulse').inner_text()
    page.locator('#restart').click()
    ready(page)
    for i,c in enumerate(cert):
        run(page,c['first']['won']['path'])
        assert '合格出窑' in page.locator('#pulse').inner_text()
        page.locator('#review').click()
        for _ in c['first']['won']['path']: page.locator('#next').click()
        assert '合格出窑' in page.locator('.replaybox').inner_text()
        page.keyboard.press('Escape')
        page.locator('#advance').click()
        ready(page)
    page.locator("[data-order]").first.wait_for()
    assert '已完成 6 / 6' in page.locator('#dialogbody').inner_text()
    page.keyboard.press('Escape')
    page.evaluate("localStorage.setItem('annealing-room-7f16ad890e-v1','{')")
    page.reload()
    ready(page)
    assert '未能读取' in page.locator('#notice').inner_text()
    phone=b.new_page(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True,reduced_motion='reduce')
    phone.goto(url)
    ready(phone)
    assert phone.locator(".sample").nth(1).locator(".boundary").inner_text()=="超限 · 将裂"
    snap(phone,"v2-over.png")
    phone.locator('[data-choice="2"]').tap()
    assert phone.locator(".sample").nth(1).locator(".boundary").inner_text()=="达限 · 可承受"
    check(phone);snap(phone,'v2-limit.png')
    phone.locator('#advance').tap()
    ready(phone)
    phone.locator('#guide').tap()
    assert '缓冲值' in phone.locator('#dialogbody').inner_text()
    phone.locator('#close').tap()
    phone.locator('#catalog').tap();phone.locator('[data-order="5"]').tap()
    check(phone)
    phone.locator('#catalog').tap();phone.locator('[data-order="0"]').tap()
    assert '2 / 4' in phone.locator('#pulse').inner_text()
    phone.set_viewport_size({'width':320,'height':660});check(phone)
    assert not errors,errors
    print('PASS · Chromium desktop 1340×880 / phone 390×844 + 320×660; assets, keyboard, touch, all 6 wins, fracture, hot deadline, restart, undo, per-order resume, reload, corrupt storage, end-to-end replay and layout.')
    print('Chromium',b.version)
    b.close()
