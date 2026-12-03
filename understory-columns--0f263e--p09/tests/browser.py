"""Open the actual offline page and exercise keyboard, mouse, touch, replay."""
import argparse,functools,http.server,json,os,shutil,threading
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

parser=argparse.ArgumentParser()
parser.add_argument('--output',type=Path,default=Path('/tmp/understory-browser'))
out=parser.parse_args().output;out.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
sample=json.loads((root/'evidence/first-match.json').read_text())
logs=[]
def log(m): logs.append(m);print(m,flush=True)
def cell(p,key):
    i='ABCDE'.index(key[0])+5*(5-int(key[1]))
    return p.locator(f'[data-cell="{i}"]')
def fit(p):assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
def snap(p,name):fit(p);p.screenshot(path=out/(name+'.png'),full_page=True)
def play(p,path,touch=False):
    for square in path:
        action=cell(p,square)
        if touch:action.tap()
        else:action.click()
def study(p,i):
    p.locator('#studies').click();p.locator('.menubtn').nth(i).click()

with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'),args=['--no-sandbox'])
    errors=[]
    desk=b.new_context(viewport={'width':1280,'height':940},reduced_motion='reduce')
    p=desk.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url)
    expect(p.locator('#name')).to_have_text('松下初光')
    snap(p,'desktop-opening')
    cell(p,'E3').focus();p.keyboard.press('Enter');cell(p,'C5').focus();p.keyboard.press('Enter')
    expect(p.locator('#guide')).to_contain_text('必须续跳')
    snap(p,'desktop-chain')
    p.reload();expect(p.locator('#guide')).to_contain_text('必须续跳')
    cell(p,'D4').focus();expect(p.locator('#layers')).to_contain_text('冷杉')
    p.keyboard.press('ArrowLeft');assert p.evaluate('document.activeElement.dataset.cell')=='6'
    cell(p,'A3').focus();p.keyboard.press('Enter');expect(p.locator('#turn')).to_contain_text('冷杉获胜')
    log('Desktop keyboard solved the opening study. D4 crown switched, mid-chain reload preserved continuation.')
    for i in range(1,6):
        study(p,i)
        for _ in range(3):
            if '获胜' in p.locator('#turn').inner_text():break
            path=p.evaluate("()=>{const x=live();return R.choice(x.b,x.s,x.seen,Studies[game.id].plies-game.moves.length).map(R.coord)}")
            play(p,path)
            p.wait_for_function("!document.getElementById('turn').textContent.includes('思考')")
        expect(p.locator('#turn')).to_contain_text('冷杉获胜')
    log('Six studies solved using board buttons against defending computer.')
    p.locator('#studies').click();expect(p.locator('#dialog-title')).to_contain_text('6 / 6');p.keyboard.press('Escape')
    p.locator('#matches').click();p.get_by_text('挑战电脑 · 你执冷杉').click();play(p,['B2','C3'])
    p.wait_for_function('game.moves.length===2');expect(p.locator('#turn')).to_contain_text('冷杉执棋')
    p.locator('#undo').click();assert p.evaluate('game.moves.length')==0
    p.locator('#records').click();p.locator('textarea').fill('{}');p.get_by_text('导入粘贴的棋谱',exact=True).click()
    expect(p.locator('#record-error')).to_contain_text('格式无效');p.keyboard.press('Escape')
    log('CPU responded, paired undo restored start, malformed record explained in dialog.')
    mob=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    m=mob.new_page();m.on('pageerror',lambda e:errors.append(str(e)));m.goto(url);play(m,['E3','C5'],True);snap(m,'mobile-chain')
    play(m,['A3'],True);expect(m.locator('#turn')).to_contain_text('冷杉获胜')
    m.locator('#matches').tap();m.get_by_text('双人同屏 · 轮流落子').tap()
    for path in sample['moves']:play(m,path.split('-'),True)
    expect(m.locator('#turn')).to_have_text('琥珀获胜')
    labels=lambda page:[c.get_attribute('aria-label') for c in page.locator('.cell').all()]
    final=labels(m)
    snap(m,'mobile-match-end');m.locator('#records').tap()
    with m.expect_download() as got:m.get_by_text('下载当前棋谱 JSON').tap()
    f=out/'roundtrip.json';got.value.save_as(f);assert json.loads(f.read_text())==sample
    m.locator('input[type=file]').set_input_files(f)
    expect(m.locator('#name')).to_have_text('逐跳复盘')
    nxt=m.get_by_text('下一步 →',exact=True);count=0
    while nxt.is_enabled():nxt.tap();count+=1
    assert count==sum(len(p.split('-'))-1 for p in sample['moves'])
    assert final==labels(m)
    log(f'Mobile touch solved a puzzle and played 20-turn local match to Amber victory. File exported, re-imported, all {count} replay steps completed; all thirteen stack labels agreed.')
    m.set_viewport_size({'width':320,'height':700});fit(m)
    m.locator('#rules').tap();expect(m.locator('#dialog-title')).to_have_text('林间棋规');fit(m)
    assert not errors,errors
    log('320px board and rules dialog fit. No uncaught browser errors.')
    b.close()
server.shutdown()
(out/'browser.txt').write_text('\n'.join(logs)+'\n')
