"""Play through UI with Chromium. Launches a loopback server on an unused port."""
import json, threading, os
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright, Error
root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
result={};errors=[]
def wait_turn(p):
    p.wait_for_function("document.querySelectorAll('#board .target').length>0 || document.querySelector('#turn').textContent.includes('获胜')")
def current(p):return p.locator('#turn').inner_text()
def record(p):
    p.locator('#record').click()
    return p.locator('#record-code').input_value()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    result['browser']=browser.version
    p=browser.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce')
    p.on('pageerror',lambda error:errors.append(str(error)))
    p.goto(url,wait_until='networkidle')
    assert p.locator('#board .cell').count()==49 and p.locator('#board .target').count()==8
    p.screenshot(path=root/'evidence/desktop.png')
    # Reach a legal destination from the beacon by keyboard.
    p.locator('[data-cell=C3]').focus();p.keyboard.press('ArrowRight');p.keyboard.press('Enter')
    wait_turn(p)
    assert p.locator('#p0loc').inner_text()=='D3' and p.locator('[data-cell=C3]').get_attribute('class').find('water')>=0
    snapshot=record(p);assert snapshot.split('/')[3].count('.')==1
    p.locator('#close').click();p.reload();wait_turn(p)
    assert record(p)==snapshot
    p.locator('#record-code').fill(snapshot[:-1]+'x');p.locator('#verify').click()
    assert '校验码不符' in p.locator('#record-error').inner_text()
    p.locator('#record-code').fill(snapshot);p.locator('#verify').click()
    assert p.locator('#frame').inner_text()=='0 / 2 手'
    p.locator('#next').click();assert p.locator('#p0loc').inner_text()=='D3'
    p.locator('#next').click();assert p.locator('#next').is_disabled()
    p.locator('#prev').click();p.locator('#exit-review').click()
    assert p.locator('#p0loc').inner_text()=='D3'
    # Tutorial really takes a move and leaves the active match alone.
    p.locator('#rules').click();p.locator('#lesson-board .target').click()
    assert '赤灯获胜' in p.locator('#sheet-body h3').inner_text()
    p.locator('#lesson-done').click()
    assert record(p)==snapshot;p.locator('#close').click()
    # Deterministic UI player, uses visible legal cells only.
    while '获胜' not in current(p):
        p.locator('#board .target').first.click();wait_turn(p)
    endtitle=current(p);finalcode=record(p);assert len(finalcode)>len(snapshot)
    final_pos=[p.locator('#p0loc').inner_text(),p.locator('#p1loc').inner_text()]
    p.locator('#verify').click()
    while not p.locator('#next').is_disabled():p.locator('#next').click()
    assert [p.locator('#p0loc').inner_text(),p.locator('#p1loc').inner_text()]==final_pos
    assert current(p)==endtitle;p.locator('#exit-review').click()
    p.locator('#new').click();p.locator('#layout-choice').select_option('narrows')
    p.locator('#level-choice').select_option('4');p.locator('#start').click()
    assert p.locator('#map-name').inner_text()=='针眼海峡'
    assert p.locator('#p0loc').inner_text()=='B4'
    p.locator('#board .target').first.click();wait_turn(p)
    result.update(desktop='1440×900',keyboard='C3 → D3 via ArrowRight + Enter',reload='exact match',invalid_checksum='rejected',lesson='completed',review='stepped forward and back, reached identical terminal result',terminal=endtitle,terminal_code=finalcode,restart='new layout, depth 4 replied')
    m=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=1,reduced_motion='reduce')
    m.on('pageerror',lambda error:errors.append(str(error)))
    m.goto(url,wait_until='networkidle');m.screenshot(path=root/'evidence/mobile.png')
    assert m.evaluate('document.documentElement.scrollWidth === innerWidth')
    m.locator('#board .target').first.tap();wait_turn(m)
    assert int(m.locator('#flood-n').inner_text())==14
    m.locator('#rules').tap();m.locator('#lesson-board .target').tap();m.locator('#lesson-done').tap()
    result['touch']='390×844 with tap move + live AI reply + interactive tutorial'
    narrow=browser.new_page(viewport={'width':320,'height':640})
    narrow.goto(url);assert narrow.evaluate('document.documentElement.scrollWidth === innerWidth')
    f=browser.new_page()
    try:
        f.goto((root/'index.html').as_uri())
    except Error as exc:
        if 'ERR_BLOCKED_BY_ADMINISTRATOR' not in str(exc): raise
        result['file_url']='blocked by managed Chromium policy; use the verified HTTP launch'
    else:
        f.locator('#board .target').first.click();wait_turn(f)
        result['file_url']='direct launch and AI move passed'
    result['overflow']='320px and 390px passed'
    result['page_errors']=errors;assert not errors
    browser.close()
server.shutdown()
(root/'evidence/v1-browser.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
