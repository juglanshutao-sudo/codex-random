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
    def choice(w): click('[data-to="'+w+'"]')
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
    goto_new_tab();assert p.locator('#chapter').inner_text()=='六人到岸。'
    p.evaluate("localStorage.setItem('baishao.paper-recourse.v1',JSON.stringify({version:1,trail:['desk','correct'],mark:1,left:2,learned:[]}))")
    p.reload()
    print('Unreachable but well-typed save after reload',snapshot())
    assert not errors,errors
    browser.close()
