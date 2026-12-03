"""Independent P09 reader checks; run from the project directory."""
from pathlib import Path
from threading import Thread
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
import json

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

with ThreadingHTTPServer(('127.0.0.1',0),Quiet) as srv,sync_playwright() as pw:
    Thread(target=srv.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':390,'height':844})
    p=ctx.new_page()
    errors=[]
    ctx.on('page',lambda page:page.on('pageerror',lambda e:errors.append(str(e))))
    p.on('pageerror',lambda e:errors.append(str(e)))
    url=f'http://127.0.0.1:{srv.server_port}/'
    p.goto(url)
    def click(n): p.locator(n).click()
    def choice(w):
        previous=p.locator('#chapter').inner_text()
        click('[data-to="'+w+'"]')
        p.wait_for_function("previous=>document.querySelector('#chapter').textContent!==previous",arg=previous)
    def goto_new_tab():
        global p
        p.close();p=ctx.new_page();p.goto(url)
    def confirm():
        click('#accept')
        p.wait_for_timeout(90)
    def undo():
        click('#undo');confirm()
    def fresh():
        click('#restart');confirm()
    def snapshot():
        return {id:p.locator('#'+id).inner_text() for id in ['chapter','currentMark','counter','factCount']}
    assert p.locator('#undo').is_disabled() and p.locator('#pin').is_disabled()
    note=p.locator('.mobile-note').bounding_box()
    first=p.locator('[data-to="ledger"]').bounding_box()
    assert note['y']+note['height']<=first['y']<844
    assert '已读证词保留' in p.locator('#mobileCost').inner_text()
    assert '结卷' in p.locator('[data-to="silence"]').inner_text()
    print('Mobile note/first choice y:',note['y'],first['y'])
    print('Origin neither empty rewind nor duplicate pin possible',snapshot())
    choice('teacher');choice('token')
    print('Direct branch',snapshot())
    before=snapshot();goto_new_tab();assert before==snapshot()
    click('#undo');p.locator('button[value="cancel"]').click();assert before==snapshot()
    undo();assert p.locator('#factCount').inner_text()=='1 件'
    print('Terminal rewind preserves testimony',snapshot())
    fresh();choice('shop');undo();choice('ledger')
    assert p.locator('[data-to="ferry"]').is_visible()
    click('#pin');confirm()
    assert p.locator('#undo').is_disabled()
    choice('ferry');choice('signed')
    print('Two-source branch',snapshot())
    undo()
    assert p.locator('#currentMark').inner_text()==p.locator('#chapter').inner_text()
    assert p.locator('#counter').inner_text().startswith('0') and p.locator('#factCount').inner_text().startswith('3')
    p.reload();assert p.locator('#undo').is_disabled()
    print('Moved bookmark then last rewind and reload',snapshot())
    fresh();choice('ledger');undo();choice('shop');undo();choice('teacher');choice('correct')
    print('Three-source ending',snapshot())
    click('#casefile summary')
    assert p.locator('#sourceList button').count()==3
    sources=p.locator('#sourceList button small').all_text_contents()
    assert sources==['从撤回处带回','从撤回处带回','卷上段落']
    saved=p.evaluate("localStorage.getItem('baishao.paper-recourse.v1')")
    for k in ('ink','horn','buttons'):
        click(f'[data-source="{k}"]')
        assert p.locator('#modal').is_visible() and p.locator('#dialogCopy').inner_text()
        p.keyboard.press('Escape')
        assert saved==p.evaluate("localStorage.getItem('baishao.paper-recourse.v1')")
    print('Readonly rereads matched sources:',sources)
    assert '用尽' in p.locator('#costHint').inner_text()
    goto_new_tab();assert p.locator('#chapter').inner_text()=='六人到岸。'
    p.evaluate("localStorage.setItem('baishao.paper-recourse.v1',JSON.stringify({version:1,trail:['desk','correct'],mark:1,left:2,learned:[]}))")
    p.reload()
    print('Unreachable but well-typed save after reload',snapshot())
    assert p.locator('#chapter').inner_text()=='那一栏，写着零。'
    assert p.locator('#factCount').inner_text()=='0 件' and '旧进度' in p.locator('#notice').inner_text()
    choice('silence')
    click('#casefile summary')
    assert '没有取得证词' in p.locator('#sourceList').inner_text()
    print('No-witness ending:',snapshot())
    fresh();choice('ledger');choice('note')
    click('#casefile summary')
    assert p.locator('#sourceList [data-source="ink"]').is_visible()
    print('Ledger ending:',snapshot())
    assert not errors,errors
    browser.close()
