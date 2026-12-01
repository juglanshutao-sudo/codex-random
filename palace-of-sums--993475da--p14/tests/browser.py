"""Operate the actual static game in Chromium; optional screenshots go into evidence/."""
from pathlib import Path
from tempfile import TemporaryDirectory
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from functools import partial
import atexit, json, os, shutil, subprocess
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
atexit.register(server.server_close)
url=f'http://127.0.0.1:{server.server_port}/'
solutions=json.loads(subprocess.check_output(['node','-e',"""const E=require('./engine'); console.log(JSON.stringify(require('./campaign').map(p=>E.solve(p)[0])))"""],cwd=ROOT))
errors=[]
def png(page,name):
    if os.environ.get('CAPTURE')=='1':
        page.screenshot(path=ROOT/'evidence'/name, animations='disabled')
def watch(p):
    p.on('pageerror',lambda e:errors.append(str(e)))
def entry(p,k,d):
    p.keyboard.press(k)
    p.keyboard.press(str(d))
def require_text(p,sel,text):
    expect(p.locator(sel)).to_contain_text(text)
def close(p):
    p.locator('#close').click()

with sync_playwright() as pw, TemporaryDirectory() as profile:
    exe=os.environ.get('CHROMIUM') or shutil.which('chromium')
    ctx=pw.chromium.launch_persistent_context(profile,executable_path=exe,headless=True,args=['--no-sandbox'],viewport={'width':1280,'height':800},reduced_motion='reduce')
    p=ctx.pages[0];watch(p);p.goto(url)
    require_text(p,'h1','Dawn Gate');expect(p.locator('#letters button')).to_have_count(4)
    p.locator('#check').click();require_text(p,'#feedback','4 letters remain')
    p.locator('#rules').click();require_text(p,'#dialog','3 + 2');p.keyboard.press('Escape')
    entry(p,'b',0);require_text(p,'#feedback','cannot be zero')
    entry(p,'y',4);require_text(p,'#feedback','outside')
    entry(p,'y',2);p.locator('#check').click();require_text(p,'#feedback','Column 1')
    entry(p,'a',2);require_text(p,'#feedback','already belongs')
    p.locator('#undo').click();require_text(p,'#assigned','0 / 4')
    entry(p,'y',0);entry(p,'b',3);p.keyboard.press('a');png(p,'desktop.png')
    assert p.locator('.carry .known').all_text_contents()==['1','0']
    p.locator('#show-carries').click();expect(p.locator('.carry').first).to_be_hidden()
    p.reload();require_text(p,'#assigned','2 / 4');expect(p.locator('.carry').first).to_be_hidden()
    p.locator('#show-carries').click();p.locator('#hint').click();require_text(p,'#hint-text','right edge')
    p.locator('#hint').click();require_text(p,'#hint-text','next column');require_text(p,'#hint','Reveal A')
    assert 'stands for' not in p.locator('#hint-text').inner_text()
    p.locator('#hint').click();require_text(p,'#hint-text','A stands for 2')
    require_text(p,'#assigned','2 / 4')
    p.locator('#chambers').click();p.get_by_role('button',name='The Moon Court',exact=False).click()
    require_text(p,'#assigned','0 / 5');entry(p,'n',0)
    p.locator('#chambers').click();p.get_by_role('button',name='The Dawn Gate',exact=False).click()
    require_text(p,'#assigned','2 / 4');require_text(p,'#hint-text','A stands for 2')
    for i,mapping in enumerate(solutions):
        for k,v in mapping.items(): entry(p,k,v)
        p.locator('#check').click()
        expect(p.locator('#dialog')).to_be_visible()
        require_text(p,'#dialog',f'{i+1} of 7')
        if i<6: p.locator('.dialog-next').click()
    require_text(p,'#dialog-title','Palace decoded');png(p,'finale.png')
    p.get_by_role('button',name='Replay chamber').click()
    require_text(p,'#assigned','0 / 8');require_text(p,'#overall','7/7')
    ctx.close()
    ctx=pw.chromium.launch_persistent_context(profile,executable_path=exe,headless=True,args=['--no-sandbox'])
    p=ctx.pages[0];watch(p);p.goto(url);require_text(p,'#title','Treasury');require_text(p,'#overall','7/7')
    ctx.close()
    browser=pw.chromium.launch(executable_path=exe,headless=True,args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce')
    p=ctx.new_page();watch(p);p.goto(url)
    p.locator('#tile-0-2').tap();p.locator('#digit-0').tap()
    p.locator('#key-B').tap();p.locator('#digit-3').tap();p.locator('#key-A').tap()
    assert p.evaluate('document.documentElement.scrollWidth === innerWidth')
    png(p,'mobile.png')
    p.locator('#chambers').tap();p.get_by_role('button',name='The Treasury',exact=False).tap()
    for w in [320,360,390,650,651,768,1024,1280]:
        p.set_viewport_size({'width':w,'height':844})
        assert p.evaluate('document.documentElement.scrollWidth === innerWidth'),w
        assert p.evaluate("""() => {const a=document.querySelector('#equation').getBoundingClientRect(),b=document.querySelector('.tablet').getBoundingClientRect();return a.left>=b.left && a.right<=b.right}"""),w
    p.set_viewport_size({'width':390,'height':844})
    p.locator('#key-S').tap();p.locator('#digit-9').tap();p.locator('#erase').tap()
    require_text(p,'#assigned','0 / 8');p.locator('#undo').tap();require_text(p,'#assigned','1 / 8')
    browser.close()
    assert not errors,errors
    print('PASS Chromium desktop and touch: rules, invalid moves, partial conflict, carry propagation, persisted toggle, clear/undo, staged hints and one-letter reveal, per-chamber resume, seven wins, campaign finale, replay and browser restart; no page errors. Eight viewport widths (320–1280) checked on the longest equation.')
