"""Exercise release analysis and two routes with an identical start/end square."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright,expect
import json,sys,threading,shutil
root=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/understory-analysis')
dest.mkdir(exist_ok=True,parents=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start()
source={'format':'understory/1','first':'F','columns':{'A3':'F','B4':'A','D4':'A','D2':'A','B2':'A'},'moves':['A3-C5-E3-C1-A3']}
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
 for viewport,mobile in [({'width':1280,'height':940},False),({'width':390,'height':844},True)]:
    c=b.new_context(viewport=viewport,is_mobile=mobile,has_touch=mobile)
    p=c.new_page();p.goto('http://127.0.0.1:'+str(server.server_port))
    tap=lambda q: q.tap() if mobile else q.click()
    cell=lambda key:p.locator('.cell[aria-label^="'+key+'，"]')
    tap(cell('E3'));tap(cell('C5'))
    expect(p.locator('#capture h3')).to_have_text('D4 · 原柱易主')
    assert [r.get_attribute('aria-label') for r in p.locator('.chipseq').all()]==['D4 取前，从顶到底：琥珀、冷杉','D4 取后，从顶到底：冷杉','C5 落柱，从顶到底：冷杉、冷杉、琥珀、琥珀']
    expect(cell('D4').locator('.capture-tag')).to_have_text('易主')
    p.screenshot(path=dest/('mobile-release.png' if mobile else 'desktop-release.png'),full_page=True)
    tap(p.locator('#records'));p.locator('textarea').fill(json.dumps(source));tap(p.get_by_text('导入粘贴的棋谱',exact=True))
    p.get_by_label('跳到手数').select_option('1')
    expect(p.locator('#capture h3')).to_have_text('B4 · 原柱移空')
    alternate=p.get_by_label('比较第 1 手的合法路径')
    assert alternate.locator('option').count()==2
    alt=alternate.locator('option').filter(has_text='变化 · A3-C1-E3-C5-A3').get_attribute('value')
    alternate.select_option(alt)
    expect(p.locator('#capture h3')).to_have_text('B2 · 原柱移空')
    assert '第 1 / 4 段' in p.locator('#tip').inner_text()
    for _ in range(3):tap(p.get_by_text('下一步 →',exact=True))
    assert p.get_by_text('下一步 →',exact=True).is_disabled()
    tap(p.get_by_text('返回实战走法',exact=True))
    expect(p.locator('#capture h3')).to_have_text('B4 · 原柱移空')
    assert p.evaluate("JSON.parse(localStorage.getItem('understory-columns-v1')).position")==source
    p.screenshot(path=dest/('mobile-ledger.png' if mobile else 'desktop-ledger.png'),full_page=True)
    assert p.evaluate('document.documentElement.scrollWidth===innerWidth')
    print(viewport,'verified live before/after stack labels, release marker, two A3→A3 four-jump paths, variation exit, untouched recorded moves.')
    c.close()
 b.close()
server.shutdown()
