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
    marker_cases=[]
    for route, direction, effect, word, winner in [('dddec',4,'own','乌龙','蓝队'),('aaaqz',3,'goal','进球','橙队'),('qqqa',0,'stuck','受困','橙队')]:
        reset(p,'kickoff','local',1);press(p,route)
        marker=p.locator(f'#pitch .target[data-d="{direction}"]')
        button=p.locator(f'#pad button[data-d="{direction}"]')
        assert marker.get_attribute('data-effect')==effect and word in button.inner_text()
        assert marker.locator('path.marker').count()==1
        button.click();assert winner+'获胜' in p.locator('#status').inner_text()
        marker_cases.append(effect)
    for surface,touch in [(p,False),(small,True)]:
        reset(surface,'finish','local',1)
        for d,key in [(2,'e'),(4,'d')]:
            b=surface.locator(f'#pad button[data-d="{d}"]');assert '反弹' in b.inner_text()
            if touch: b.tap()
            else: surface.keyboard.press(key)
        assert surface.locator('#pitch [data-effect=goal]').count()==3
        assert '进球' in surface.locator('#pad button[data-d="2"]').inner_text()
        if touch:surface.locator('#pad button[data-d="2"]').tap()
        else:surface.keyboard.press('e')
        assert '蓝队获胜' in surface.locator('#status').inner_text()
        surface.locator('#prev').click();assert '已访点 K5' in surface.locator('#status').inner_text()
        surface.locator('#prev').click();assert '已访点 J5' in surface.locator('#status').inner_text()
        assert count(surface)=='14 / 16 步'
        surface.locator('#scrub').focus();surface.keyboard.press('Home');assert '中圈 F5' in surface.locator('#status').inner_text()
        surface.locator('#next').click();assert '新点' in surface.locator('#status').inner_text()
        assert surface.locator('#scrub').get_attribute('max')=='16'
    reset(p,'kickoff','local',0);press(p,'qqqqz')
    p.locator('#prev').click();assert '边线点 B1' in p.locator('#status').inner_text()
    for surface,touch in [(p,False),(small,True)]:
        reset(surface,'finish','ai',1)
        if touch:surface.locator('#analyze').tap()
        else:surface.locator('#analyze').focus();surface.keyboard.press('Enter')
        choice=surface.locator('#candidates button[data-d="2"]')
        assert '蓝队可锁胜' in choice.inner_text() and choice.get_attribute('aria-pressed')=='true'
        assert '东门球门线' in surface.locator('#line-steps li').last.inner_text()
        if touch: surface.screenshot(path=str(root/'evidence/tactics-small.png'))
        else: surface.screenshot(path=str(root/'evidence/tactics.png'))
        other=surface.locator('#candidates button[data-d="0"]')
        if touch:other.tap()
        else:other.focus();surface.keyboard.press('Enter')
        assert '三笔未定' in other.inner_text() and other.get_attribute('aria-pressed')=='true'
        assert '东门球门线' not in surface.locator('#line-steps').inner_text()
        surface.locator('#close-tactics').click();assert count(surface)=='13 / 13 步'
        surface.locator('#pad button[data-d="2"]').click();surface.locator('#pad button[data-d="4"]').click()
        if touch:surface.screenshot(path=str(root/'evidence/chance-small.png'))
        press(surface,'e');assert surface.locator('#analyze').is_disabled()
        surface.locator('#prev').click();surface.locator('#analyze').click()
        assert '实战' in surface.locator('#candidates [aria-pressed=true]').inner_text()
        surface.locator('#close-tactics').click();assert count(surface)=='15 / 16 步'
    reset(p,'kickoff','ai',12)
    p.keyboard.press('d');p.locator('#analyze').click();p.wait_for_timeout(550);assert count(p)=='1 / 1 步'
    p.keyboard.press('Escape');p.wait_for_function("document.querySelector('#scrub').max==='2'")
    assert not errors,errors
    print(json.dumps({'browser':browser.version,'initial':before,'desktop':[1366,900],'small':[390,844],'touchPad':box,'reducedMotion':True,'tactics':['keyboard and touch alternatives','different continuation','AI pause/resume','actual move in replay','terminal disabled','no history mutation'],'markers':marker_cases+['blue east goal'],'replayChecks':['new point','visited J5 and K5','boundary B1','zero','unchanged length','terminal explanations'],'actualFlows':['board click','keyboard bounce','illegal reverse','reload','goal','own goal','corner','seeded finish','AI response','step replay','resume','touch pad and pitch'],'pageErrors':errors},ensure_ascii=False,indent=2))
    browser.close()
server.shutdown()
