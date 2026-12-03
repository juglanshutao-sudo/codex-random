"""Requires Python Playwright, chromium, clingo 5.8 and Node. Pass the project path."""
import json, pathlib, random, shutil, subprocess, sys
import clingo
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
root = pathlib.Path(sys.argv[1]).resolve()
def cli(args,source):
    return subprocess.run(['node',str(root/'cli.js'),*args],input=source,text=True,capture_output=True)
rng=random.Random(20261214)
for i in range(30):
    atoms=list('abcde')
    lines=[]
    for j in range(rng.randrange(1,11)):
        head=rng.choice(['',*atoms]); pos=rng.sample(atoms,rng.randrange(3)); neg=rng.sample(atoms,rng.randrange(3))
        body=', '.join(pos+['not '+a for a in neg])
        lines.append((head+' :- '+body if body or not head else head)+'.')
    source='\n'.join(lines)
    ctl=clingo.Control(['0','--warn=none']); ctl.add('base',[],source); ctl.ground([('base',[])])
    with ctl.solve(yield_=True) as it:
        expected={tuple(sorted(str(a) for a in m.symbols(atoms=True))) for m in it}
    got=json.loads(cli(['solve','-'],source).stdout)
    assert {tuple(row) for row in got['models']}==expected, (source,got,expected)
print("30 fresh seeded random normal programs through public stdin CLI agree with clingo", clingo.__version__)
bad=cli(['inspect','-','zz'],'a.')
assert bad.returncode==2 and not bad.stdout
print("unknown CLI candidate",bad.returncode,bad.stderr.strip())
with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=root)) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':390,'height':844})
    errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    page.locator('#example').select_option('lecture')
    page.locator('#atoms button[data-atom=q]').click()
    page.locator('#atoms button[data-atom=p]').click()
    assert '无支撑' in page.locator('#trace').inner_text()
    page.locator('#save').click(); before=page.locator('#verdict').inner_text()
    page.locator('#solve').click(); after=page.locator('#verdict').inner_text()
    status=page.locator('#saveState').inner_text()
    page.reload(); restored=page.locator('#verdict').inner_text()
    print("save → compute unchanged → reload:",repr(before),repr(after),repr(status),repr(restored))
    assert before==after==restored and '已保存' in status
    source='\n'.join('g'+str(i)+'.' for i in range(13))
    page.locator('#source').fill(source); page.locator('#solve').click()
    assert '超出上限' in page.locator('#count').inner_text() and page.locator('#atoms button').count()==13
    page.locator('#source').fill('a :- a.\n:- not a.')
    page.locator('#solve').click()
    assert '0 个答案' in page.locator('#count').inner_text()
    print("zero models and candidate view at 13 atoms; Chromium",browser.version,"uncaught JS errors:",errs)
    page.locator('#source').fill('BAD_'+('x'*150)+'.');page.locator('#solve').click()
    width=page.evaluate('document.documentElement.scrollWidth')
    print('mobile invalid long token: viewport=390 document width=',width)
    assert width==390
    source='\n'.join(x for i in range(6) for x in (f'a{i} :- not b{i}.',f'b{i} :- not a{i}.'))
    page.locator('#source').fill(source);page.locator('#solve').click()
    count=page.locator('#modelChoice option:not(:disabled)').count()
    assert count==64
    page.locator('#modelChoice').select_option(index=64)
    assert '是稳定模型' == page.locator('#verdict strong').inner_text()
    page.locator('#source').focus()
    for key in ('Tab','Tab','Enter','Tab'):page.keyboard.press(key)
    assert page.evaluate('document.activeElement.dataset.atom')=='a0'
    html_width=page.evaluate('document.documentElement.scrollWidth')
    assert html_width==390 and not errs
    page.screenshot(path=str(pathlib.Path(__file__).with_name('systems-final-mobile.png')))
    print('64th answer',page.locator('#verdict').inner_text().splitlines()[-1], 'keyboard focus',page.evaluate('document.activeElement.dataset.atom'))
    page.set_viewport_size({'width':1280,'height':800})
    page.locator('#example').select_option('lecture')
    page.locator('#atoms button[data-atom=q]').click()
    page.locator('#atoms button[data-atom=p]').click()
    assert '真子模型' in page.locator('#trace').inner_text()
    page.evaluate('scrollTo(0,0)')
    page.screenshot(path=str(pathlib.Path(__file__).with_name('systems-final-desktop.png')))
    page.set_viewport_size({'width':390,'height':844})
    page.locator('#source').fill(source);page.locator('#solve').click()
    offset=page.locator('#trialTitle').evaluate('e=>e.getBoundingClientRect().top+scrollY')
    print('12-atom six-independent-choices program, models:',count,'candidate section scroll offset:',round(offset),'viewport height 844')
    browser.close()
