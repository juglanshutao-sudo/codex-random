"""Drive the public controls on order three, independently of solver fixtures."""
import json, os, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
base=Path(__file__).resolve().parents[1]
class Silent(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Silent,directory=str(base)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
def ready(p):
    expect(p.locator('main')).to_have_attribute('aria-busy','false')
def select(p,i):
    p.locator('#catalog').click()
    p.locator(f'[data-order="{i}"]').click()
def win(p,actions):
    for a in actions:
        p.locator(f'[data-choice="{a}"]').click()
        p.locator('#advance').click()
        ready(p)
    expect(p.locator('#pulse')).to_have_text('合格出窑')
def restart(p):
    p.locator('#restart').click()
    ready(p)
def final_frame(p,phrase):
    p.locator('#bestReview').click()
    p.locator('[data-frame="6"]').click()
    expect(p.locator('.replaybox')).to_contain_text(phrase)
    expect(p.locator('.framevals')).to_contain_text('C')
    expect(p.locator('.replaybox')).to_contain_text('合格出窑')
with sync_playwright() as play:
    b=play.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1280,'height':900})
    p.goto(url)
    select(p,2)
    expect(p.locator('#bestReview')).to_be_hidden()
    win(p,'010021')
    expect(p.locator('#bestScore')).to_have_text('个人最佳 3 块 / 最少 2 块')
    restart(p)
    win(p,'010022')
    final_frame(p,'隔开 A·B')
    expect(p.locator('.replaybox')).to_contain_text('当前这次试排在同一拍选择了「隔开 B·C」')
    p.keyboard.press('Escape')
    restart(p)
    win(p,'010020')
    expect(p.locator('#bestScore')).to_have_text('个人最佳 2 块 / 最少 2 块')
    p.screenshot(path=str(base/'evidence/v3-optimum.png'),full_page=True)
    restart(p)
    win(p,'010021')
    restart(p)
    select(p,0)
    p.reload()
    select(p,2)
    expect(p.locator('#bestScore')).to_have_text('个人最佳 2 块 / 最少 2 块')
    expect(p.locator('#record')).to_have_text('等待第一拍')
    p.set_viewport_size({'width':390,'height':844})
    final_frame(p,'直通')
    expect(p.locator('.replaybox')).to_contain_text('隔板余量 1')
    p.screenshot(path=str(base/'evidence/v3-replay.png'))
    p.keyboard.press('Escape')
    expect(p.locator('#record')).to_have_text('等待第一拍')
    # Real V1 payload: an extant winning route is migratable. A historical
    # flag with no longer retained route must not invent a replay.
    q=b.new_page()
    legacy={'order':0,'runs':[[2,0,0,1],[],[],[],[],[]],'wins':[True,True,False,False,False,False],'choice':0}
    q.add_init_script("localStorage.setItem('annealing-room-7f16ad890e-v1',"+json.dumps(json.dumps(legacy))+")")
    q.goto(url)
    expect(q.locator('#bestScore')).to_have_text('个人最佳 2 块 / 最少 2 块')
    restart(q)
    q.reload()
    expect(q.locator('#bestReview')).to_be_visible()
    select(q,1)
    expect(q.locator('#bestReview')).to_be_hidden()
    q.locator('#catalog').click()
    expect(q.locator('[data-order="1"]')).to_contain_text('已出窑')
    print('PASS · order 03: first win 010021 (3 boards), tied 010022 retains first, 010020 improves to 2, worse 010021 retains best. Reload, order switch and reset retain frame 6: straight through, 1 board left, won. Replay does not change the active run.')
    print('PASS · valid V1 winning route recovered; reset and reload preserve it; V1 historical flag without a route keeps its badge and does not fabricate replay.')
    print('Chromium',b.version)
    b.close()
