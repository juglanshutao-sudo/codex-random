"""Two counterfactual replays: losing branch over a win, winning branch over a loss."""
import json,shutil,threading
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
sv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
threading.Thread(target=sv.serve_forever,daemon=True).start()
URL=f'http://127.0.0.1:{sv.server_port}/'
ROUTE=json.loads((ROOT/'evidence/v0-courses.json').read_text())[8]['route']
def move(p,a,touch=False):
    loc=p.locator('#circle' if a==6 else f'[data-action="{a}"]')
    if touch:loc.tap()
    else:loc.click()
def official(p):
    return p.evaluate("""() => {const r=JSON.parse(localStorage.getItem('cloudmark.rally.flight.v1'));return [r.seed,r.actions,r.best]}""")
with sync_playwright() as api:
    b=api.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    page=b.new_page(viewport=dict(width=1280,height=900));page.goto(URL)
    for a in ROUTE:move(page,a)
    before=official(page)
    assert before[2]=={'9':12}
    page.locator('#replay').click();page.locator('#circle').click();page.locator('#fork').click()
    assert '试飞' in page.locator('#status').inner_text()
    # Take a westerly detour instead of the original first orbit.
    move(page,5)
    assert '原航迹' in page.locator('#comparison').inner_text() and '试飞' in page.locator('#comparison').inner_text()
    assert '低 200 米' in page.locator('#comparison').inner_text()
    page.reload()
    assert '试飞' in page.locator('#status').inner_text() and official(page)==before
    page.screenshot(path=ROOT/'evidence/v3-fork-desktop.png',full_page=True)
    page.locator('#reset').click();assert page.locator('#turn').inner_text().startswith('01')
    move(page,5)
    for _ in range(5):move(page,6)
    assert '试飞 · 迫降' in page.locator('#status').inner_text()
    page.locator('#circle').click()
    assert '回放 1 / 12' in page.locator('#status').inner_text()
    page.locator('#replay').click();assert page.locator('#status').inner_text()=='完赛'
    assert official(page)==before
    print('009 scored win 12 beats, best 12; fork at beat 1 westward vs orbit: 200m lower; refreshed, retried, landed and returned to exact source beat. Original actions and best identical.')
    # The older format never stored a practice property.
    page.evaluate("() => {const k='cloudmark.rally.flight.v1',r=JSON.parse(localStorage.getItem(k));delete r.practice;localStorage.setItem(k,JSON.stringify(r));}")
    page.reload();assert official(page)==before and page.locator('#status').inner_text()=='完赛'
    # An invalid branch must not discard the scored flight.
    page.evaluate("() => {const k='cloudmark.rally.flight.v1',r=JSON.parse(localStorage.getItem(k));r.practice={from:1,suffix:[99]};localStorage.setItem(k,JSON.stringify(r));}")
    page.reload();assert official(page)==before and page.locator('#status').inner_text()=='完赛'
    print('Legacy record and damaged branch suffix both recovered the intact official route, best and outcome.')
    m=b.new_context(viewport=dict(width=390,height=844),is_mobile=True,has_touch=True)
    mobile=m.new_page();mobile.goto(URL)
    for _ in range(7):move(mobile,6,True)
    losing=official(mobile);assert losing[2]=={}
    mobile.locator('#replay').tap();mobile.locator('#fork').tap()
    for a in ROUTE:move(mobile,a,True)
    assert '试飞 · 完赛' in mobile.locator('#status').inner_text()
    assert '原航迹止于第 7 拍' in mobile.locator('#comparison').inner_text()
    assert official(mobile)==losing
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    mobile.screenshot(path=ROOT/'evidence/v3-fork-mobile.png',full_page=True)
    mobile.locator('#replay').tap();mobile.locator('#replay').tap()
    assert mobile.locator('#status').inner_text()=='迫降' and official(mobile)==losing
    print('390px touch: 7-beat official landing, 12-beat branch finish; comparison identified source end at beat 7; official best still empty. Returned to original landing.')
    b.close()
sv.shutdown();sv.server_close()
