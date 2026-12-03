"""Reproduce our interactive checks using installed Python Playwright and Chromium."""
import json, os, sys, tempfile, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
os.environ.setdefault('XDG_CONFIG_HOME', tempfile.mkdtemp(prefix='p11-config-'))
os.environ.setdefault('XDG_CACHE_HOME', tempfile.mkdtemp(prefix='p11-cache-'))
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
errors=[]
def reset(page,kind,mode,seed):
    page.locator('#new').click()
    page.locator('#kind').select_option(kind);page.locator('#mode').select_option(mode)
    page.locator('#seed').fill(str(seed));page.get_by_role('button',name='开赛',exact=True).click()
def count(page):return page.locator('#count').inner_text()
def press(page,keys):
    for k in keys:page.keyboard.press(k)
with sync_playwright() as w:
    browser=w.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--disable-dev-shm-usage'])
    p=browser.new_page(viewport={'width':1366,'height':900},device_scale_factor=1)
    p.on('pageerror',lambda e:errors.append(str(e)));p.goto(url);p.locator('.target').first.wait_for()
    p.screenshot(path=str(root/'evidence/desktop.png'))
    before=count(p);p.locator('#pitch .target').first.click()
    p.wait_for_function("document.querySelector('#count').textContent!=='18 / 18 步'")
    p.locator('#prev').click();assert p.locator('#field-state').inner_text()=='棋谱回放'
    p.locator('#rejoin').click()
    reset(p,'kickoff','local',12)
    press(p,['d','z','w']);assert '继续出球' in p.locator('#status').inner_text()
    assert count(p)=='3 / 3 步';press(p,['x']);assert count(p)=='3 / 3 步'
    assert '无法出球' in p.locator('#status').inner_text()
    p.reload();assert count(p)=='3 / 3 步'
    for keys,outcome in [('qqqaq','无路可走'),('dddecd','乌龙球'),('aaaqza','球门线')]:
        reset(p,'kickoff','local',12);press(p,keys)
        assert outcome in p.locator('#status').inner_text(),(keys,p.locator('#status').inner_text())
        assert p.locator('#pad button:enabled').count()==0
    reset(p,'finish','ai',1);press(p,['e','d','e'])
    assert '蓝队获胜'==p.locator('#turn').inner_text()
    p.screenshot(path=str(root/'evidence/goal.png'))
    p.locator('#help').click();assert p.locator('#rules').is_visible();p.keyboard.press('Escape')
    reset(p,'kickoff','ai',12);p.keyboard.press('d');p.wait_for_function("Number(document.querySelector('#scrub').max)>=2")
    assert p.locator('#turn').inner_text()=='蓝队出球'
    p.locator('#prev').click();p.wait_for_timeout(530);assert count(p)=='1 / 2 步'
    p.locator('#rejoin').click();assert count(p)=='2 / 2 步'
    small=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce')
    small.on('pageerror',lambda e:errors.append(str(e)));small.goto(url);small.locator('.target').first.wait_for()
    assert small.evaluate("document.documentElement.scrollWidth===innerWidth")
    assert small.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
    small.screenshot(path=str(root/'evidence/small.png'))
    reset(small,'kickoff','local',0)
    b=small.locator('#pad button[data-d="4"]');box=b.bounding_box();assert min(box['width'],box['height'])>=44
    b.tap();assert count(small)=='1 / 1 步';small.locator('#pitch .target').first.tap();assert count(small)=='2 / 2 步'
    assert not errors,errors
    print(json.dumps({'browser':browser.version,'initial':before,'desktop':[1366,900],'small':[390,844],'touchPad':box,'reducedMotion':True,'actualFlows':['board click','keyboard bounce','illegal reverse','reload','goal','own goal','corner','seeded finish','AI response','step replay','resume','touch pad and pitch'],'pageErrors':errors},ensure_ascii=False,indent=2))
    browser.close()
server.shutdown()
