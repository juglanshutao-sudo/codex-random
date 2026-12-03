"""Regression for V1 independent review: exact restart, completed turns, inspection."""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import threading,shutil
root=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/understory-restart')
dest.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
def record(p,obj):
    p.tap('#records');p.locator('textarea').fill(json.dumps(obj));p.get_by_text('导入粘贴的棋谱',exact=True).tap()
    p.get_by_text('返回棋局',exact=True).tap()
def cell(p,key):return p.locator('.cell[aria-label^="'+key+'，"]')
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    p=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    p.goto('http://127.0.0.1:'+str(server.server_port)+'/')
    assert cell(p,'D4').locator('.inspect-tag').is_visible()
    cell(p,'E3').tap();assert cell(p,'E3').locator('.inspect-tag').is_visible()
    rec={'format':'understory/1','first':'A','columns':{'A5':'FF','E1':'AA'},'moves':[]}
    record(p,rec);p.get_by_text('接续双人对局',exact=True).tap()
    expect(p.locator('#tip')).to_contain_text('琥珀先行')
    cell(p,'E1').tap();cell(p,'D2').tap();p.reload();p.tap('#restart')
    expect(p.locator('#turn')).to_have_text('琥珀执棋')
    assert p.evaluate("JSON.parse(localStorage.getItem('understory-columns-v1')).position")==rec
    print('Amber-first custom continuation survives play, refresh, restart; exact columns, first side, empty recorded moves restored.')
    record(p,json.loads((root/'evidence/first-match.json').read_text()))
    expect(p.locator('#progress')).to_have_text('已走 20 手')
    p.evaluate('scrollTo(0,0)');top=p.locator('#board-review').bounding_box()
    assert top['y']+top['height']<844
    p.screenshot(path=dest/'mobile-end.png',full_page=True)
    print('Terminal label and visible replay entry:',p.locator('#progress').inner_text(),'button bottom',round(top['y']+top['height']))
    b.close()
server.shutdown()
