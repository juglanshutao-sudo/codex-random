"""复演独立评审的五手棋谱，核对实战、复盘终局及导入状态。"""
import argparse, json, shutil, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--stage',choices=['before','v2','v3'],default='v3')
stage=parser.parse_args().stage
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def visit_last(p):
    p.locator('#review').click()
    while p.locator('#next').is_enabled(): p.locator('#next').click()
    return p.locator('#replayBar').inner_text()

def import_game(p, game):
    p.locator('#replays').click()
    p.locator('#file').set_input_files({'name':'match.json','mimeType':'application/json','buffer':json.dumps(game).encode()})
    p.wait_for_function('!document.querySelector("dialog").open')

def select(p,r,x):
    p.locator(f'.marker.open[data-r="{r}"][data-x="{x}"]').click()
    p.locator('#commit').click()

with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as server,sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--disable-dev-shm-usage','--disable-background-networking'])
    p=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
    errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    url='http://127.0.0.1:'+str(server.server_port)+'/'
    p.goto(url)
    p.locator('#choose').click();p.locator('#mode').select_option('duo')
    p.locator('#level').select_option('2');p.locator('#setup button[type=submit]').click()
    moves=[(1,5),(1,8),(0,7),(2,6),(2,3)]
    for r,x in moves: select(p,r,x)
    assert '甲方获胜' in p.locator('#selection').inner_text()
    plate=p.locator('.plate').inner_text()
    replay=visit_last(p)
    print('题图',plate,'；当前',p.locator('#sampleid').inner_text())
    print('复盘末帧',replay.replace('\n',' '))
    if stage=='before':
        assert '赤峡露头' in plate and '获胜' not in replay
    else:
        assert '封面' in plate and '赤峡露头' not in plate
        assert all(t in replay for t in ['C·03','甲方获胜','乙方没有合法切口'])
        p.locator('#live').click()
        for mode in ['solo','duo']:
            game={'format':'faultline/1','seed':109,'level':2,'mode':mode,'moves':[{'r':r,'x':x} for r,x in moves]}
            import_game(p,game)
            replay=visit_last(p);winner='你获胜' if mode=='solo' else '甲方获胜'
            assert winner in replay and '没有合法切口' in replay
            p.locator('#live').click()
        p.locator('#choose').click();p.locator('#level').select_option('1');p.locator('#setup button[type=submit]').click()
        assert '潮汐台地' in p.locator('#sampleid').inner_text() and '封面' in p.locator('.plate').inner_text()
        print('三种终局入口和第二、第三勘区图注通过。')
    if stage=='v3':
        import_game(p,game)
        p.locator('#studyOpen').click()
        assert '双方都守住了已有胜机' in p.locator('.study-head').inner_text()
        assert p.locator('[data-variant="alternative"]').count()==0
        p.locator('#dismiss').click()
        issue=json.loads((root/'examples/第三手失机.json').read_text())
        import_game(p,issue)
        initial=p.evaluate('localStorage.getItem("faultline.duel.session.v1")')
        p.locator('#studyOpen').tap()
        assert '第 3 手' in p.locator('.study-head').inner_text()
        assert '首次错过胜机' in p.locator('.study-head').inner_text()
        assert 'A·06' in p.locator('.study-move').inner_text()
        assert '对方可以切' in p.locator('#studyReason').inner_text()
        p.locator('[data-variant="alternative"]').tap()
        assert 'B·02' in p.locator('.study-move').inner_text()
        assert '3 → 0' in p.locator('.study-move').inner_text()
        count=p.locator('#studyReply option').count();assert count>=2
        answers=[]
        for i in range(count):
            p.locator('#studyReply').select_option(str(i))
            answers.append(p.locator('#studyAnswer').inner_text())
        assert len(set(answers))==count
        assert p.locator('#studyRock .study-cut').get_attribute('data-x')=='2'
        p.screenshot(path=root/'evidence/v3-mobile-strategy.png',animations='disabled')
        p.set_viewport_size({'width':320,'height':640})
        assert p.locator('dialog').evaluate('(d)=>d.scrollWidth <= d.clientWidth')
        desktop=b.new_page(viewport={'width':1280,'height':850},locale='zh-CN')
        desktop.on('pageerror',lambda e:errors.append(str(e)))
        desktop.goto(url);import_game(desktop,issue)
        desktop.locator('#studyOpen').click()
        desktop.locator('[data-variant="alternative"]').focus();desktop.keyboard.press('Enter')
        desktop.locator('#studyReply').focus();desktop.keyboard.press('ArrowDown')
        assert 'B·04' in desktop.locator('#studyAnswer').inner_text()
        desktop.screenshot(path=root/'evidence/v3-desktop-strategy.png',animations='disabled')
        desktop.keyboard.press('Escape');assert not desktop.locator('dialog').is_visible()
        desktop.close()
        p.locator('#dismiss').click()
        p.reload();assert p.evaluate('localStorage.getItem("faultline.duel.session.v1")')==initial
        last=visit_last(p);assert '甲方获胜' in last
        print('无失机示例、第三手跨岩芯替代、逐项应对、教学后刷新原谱均通过。')
        print('应对枚举：',*answers)
    assert not errors,errors
    b.close();server.shutdown()
