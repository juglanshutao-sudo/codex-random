"""Independent browser review of a published sample and an imported Amber-first miniature."""
import json, threading,shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    p=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
    p.goto('http://127.0.0.1:'+str(server.server_port))
    def cell(s):return p.locator('[data-cell]').filter(visible=True).and_(p.locator('[aria-label^="'+s+'，"]'))
    cell('E3').tap();cell('C5').tap()
    assert '冷杉' in cell('D4').get_attribute('aria-label') and '必须续跳' in p.locator('#guide').inner_text()
    p.reload();assert '必须续跳' in p.locator('#guide').inner_text()
    cell('A3').tap();assert '冷杉获胜' in p.locator('#turn').inner_text()
    p.get_by_text('逐跳回放',exact=True).tap();p.get_by_text('下一步 →',exact=True).tap()
    print('First capture replay:',p.locator('#guide').inner_text())
    assert 'D4 易主' in p.locator('#guide').inner_text()
    p.get_by_text('返回棋局',exact=True).tap();p.tap('#restart');assert p.locator('#undo').is_disabled()
    p.tap('#matches');p.get_by_text('双人同屏 · 轮流落子').tap()
    original=json.loads((root/'evidence/first-match.json').read_text())
    for turn in original['moves']:
        for square in turn.split('-'):cell(square).tap()
    print('Finished actual game:',len(original['moves']),p.locator('#turn').inner_text(),p.locator('#progress').inner_text())
    assert '获胜' in p.locator('#turn').inner_text() and '已走 20 手' in p.locator('#progress').inner_text()
    replay=p.get_by_text('逐跳回放',exact=True);p.evaluate('scrollTo(0,0)');box=replay.bounding_box();assert box['y']+box['height']<=844
    p.tap('#records')
    custom={'format':'understory/1','first':'A','columns':{'A5':'FF','E1':'AA'},'moves':[]}
    p.locator('textarea').fill(json.dumps(custom));p.get_by_text('导入粘贴的棋谱').tap()
    p.get_by_text('返回棋局',exact=True).tap();p.get_by_text('接续双人对局',exact=True).tap()
    print('Imported continuation:',p.locator('#turn').inner_text(),p.locator('#tip').inner_text())
    cell('E1').tap();cell('D2').tap();p.reload();assert '琥珀、琥珀' in cell('D2').get_attribute('aria-label')
    p.tap('#restart')
    restored=p.evaluate("JSON.parse(localStorage.getItem('understory-columns-v1')).position");assert restored==custom
    assert '琥珀先行' in p.locator('#tip').inner_text()
    print('Restart of custom game:',p.locator('#turn').inner_text(),cell('A5').get_attribute('aria-label'),cell('E1').get_attribute('aria-label'))
    loop={'format':'understory/1','first':'F','columns':{'A3':'FA','B4':'AF','D4':'AA','D2':'AA','B2':'AF'},'moves':['A3-C1-E3-C5-A3']}
    p.tap('#records');p.locator('textarea').fill(json.dumps(loop));p.get_by_text('导入粘贴的棋谱').tap();p.get_by_label('跳到手数').select_option('1')
    assert 'B2' in p.locator('#capture h3').inner_text()
    seq=[el.get_attribute('aria-label') for el in p.locator('.chipseq').all()]
    assert seq[0].endswith('琥珀、冷杉') and seq[1].endswith('冷杉') and seq[2].endswith('冷杉、琥珀、琥珀'),seq
    alt=p.get_by_label('比较第 1 手的合法路径');opt=alt.locator('option').filter(has_text='A3-C5-E3-C1-A3');alt.select_option(opt.get_attribute('value'))
    assert 'B4' in p.locator('#capture h3').inner_text()
    for _ in range(3):p.get_by_text('下一步 →',exact=True).tap()
    assert 'A3，冷杉、琥珀、琥珀、琥珀、琥珀、琥珀' in cell('A3').get_attribute('aria-label')
    p.get_by_text('返回实战走法',exact=True).tap();assert 'B2' in p.locator('#capture h3').inner_text()
    assert p.evaluate("JSON.parse(localStorage.getItem('understory-columns-v1')).position")==loop
    print('Alternative four-hop circuit, switched crown, 6-layer destination, recorded return undisturbed; restart exactly equal to source, replay fits screen.')
    b.close()
server.shutdown()
