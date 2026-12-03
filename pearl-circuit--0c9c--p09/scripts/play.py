"""Play via native buttons on desktop and a touch viewport. See README for setup."""
from pathlib import Path
from argparse import ArgumentParser
from playwright.sync_api import sync_playwright
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread

ROOT=Path(__file__).resolve().parents[1]
parser=ArgumentParser()
parser.add_argument('--prefix',default='final')
args=parser.parse_args()
evidence=ROOT/'evidence'
def capture(page,label):
    page.screenshot(path=str(evidence/f'{args.prefix}-{label}.png'),animations='disabled')
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for mobile in [False,True]:
        ctx=browser.new_context(viewport={'width':390 if mobile else 1300,'height':844 if mobile else 900},has_touch=mobile,is_mobile=mobile,reduced_motion='reduce')
        page=ctx.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        assert page.title().startswith('Pearl Circuit')
        edges=page.locator('.edge')
        solution=page.evaluate("""()=>{const g=PearlEngine.model(PEARL_LEVELS[0].n,PEARL_LEVELS[0].clues);
          const s=PearlEngine.solve(g).solutions[0]; return g.edges.map(([a,b,i],k)=>(s[a]&(1<<i))?k:-1).filter(k=>k>=0);}""")
        def hit(edge):
            if mobile:edges.nth(edge).tap()
            else:edges.nth(edge).click()
        capture(page,'mobile-empty' if mobile else 'desktop-empty')
        for edge in solution[:7]:hit(edge)
        assert edges.nth(solution[0]).get_attribute('aria-label').endswith('line')
        page.locator('#hint').click()
        assert '·' in page.locator('#feedback').inner_text()
        if mobile:
            page.wait_for_function("document.getElementById('feedback').getBoundingClientRect().bottom<=innerHeight+1")
        capture(page,'mobile' if mobile else 'desktop')
        page.locator('#cross').click()
        non=next(i for i in range(edges.count()) if i not in solution)
        hit(non)
        assert edges.nth(non).get_attribute('aria-label').endswith('marked X')
        page.locator('#undo').click()
        assert edges.nth(non).get_attribute('aria-label').endswith('empty')
        page.locator('#redo').click()
        page.reload()
        assert edges.nth(non).get_attribute('aria-label').endswith('marked X')
        page.locator('#next').click()
        assert page.locator('#puzzlename').inner_text()=='Salt meadow'
        page.locator('#book').click()
        page.locator('#catalog button').first.click()
        assert edges.nth(non).get_attribute('aria-label').endswith('marked X')
        page.locator('#restart').click()
        page.locator('#cancel').click()
        assert edges.nth(non).get_attribute('aria-label').endswith('marked X')
        page.locator('#restart').click()
        page.locator('#clear').click()
        assert edges.nth(non).get_attribute('aria-label').endswith('empty')
        page.locator('#undo').click()
        for edge in solution[7:]:hit(edge)
        assert 'Loop complete' in page.locator('#feedback').inner_text()
        assert '1 / 6' in page.locator('#progress').inner_text()
        page.reload()
        assert 'Loop complete' in page.locator('#feedback').inner_text()
        if not mobile:
            capture(page,'win')
            page.locator('#next').click()
            edges.first.focus()
            page.keyboard.press('ArrowRight')
            page.keyboard.press('Enter')
            assert page.locator('.edge:focus').get_attribute('aria-label').endswith('line')
            page.keyboard.press('Control+z')
            assert page.locator('.edge:focus').get_attribute('aria-label').endswith('empty')
        assert not errors,errors
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        print(json.dumps({'viewport':page.viewport_size,'touch':mobile,'drawn_to_completion':len(solution),'page_errors':errors,'checks':['mark','undo','redo','reload','level switching','reset','win','no horizontal overflow']}))
        ctx.close()
    browser.close()
