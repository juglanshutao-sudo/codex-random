from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
import json

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

with ThreadingHTTPServer(('127.0.0.1',0),Quiet) as srv,sync_playwright() as pw:
    Thread(target=srv.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    ctx=browser.new_context(); a=ctx.new_page(); b=ctx.new_page()
    url=f'http://127.0.0.1:{srv.server_port}'
    key='baishao.paper-recourse.v1'
    a.goto(url);b.goto(url)
    a.locator('[data-to="ledger"]').click()
    b.wait_for_function("document.querySelector('#chapter').textContent==='透过一个零。'")
    b.locator('#pin').click()
    a.locator('#undo').click();a.locator('#accept').click()
    b.wait_for_function("document.querySelector('#chapter').textContent==='那一栏，写着零。'&&!document.querySelector('#modal').open")
    assert b.locator('#counter').inner_text()=='1 / 2 联'
    assert b.locator('#factCount').inner_text()=='1 件'
    print('Moving the bookmark from an old confirmation was cancelled after A rewound. Both tabs retain ink and one ticket.')
    # Delay both normal button handlers immediately before their writes.
    a.evaluate("""key=>{navigator.locks.request(key,()=>new Promise(r=>{window.unlockLabGate=r}));}""",key)
    a.wait_for_function("typeof window.unlockLabGate==='function'")
    a.locator('[data-to="shop"]').click()
    b.locator('[data-to="teacher"]').click()
    assert a.locator('#chapter').inner_text()==b.locator('#chapter').inner_text()=='那一栏，写着零。'
    a.evaluate('window.unlockLabGate()')
    a.wait_for_function("document.querySelector('#chapter').textContent!=='那一栏，写着零。'")
    b.wait_for_function("document.querySelector('#chapter').textContent!=='那一栏，写着零。'")
    assert a.locator('#chapter').inner_text()==b.locator('#chapter').inner_text()=='试音用的是乘法表。'
    data=json.loads(a.evaluate("k=>localStorage.getItem(k)",key))
    assert data['trail']==['desk','shop'] and data['learned']==['ink','horn'] and data['left']==1
    print('Concurrent reader actions serialized:',data)
    b.reload()
    assert b.locator('#factCount').inner_text()=='2 件'
    print('State after reload:',b.locator('#chapter').inner_text(),b.locator('#counter').inner_text())
    browser.close()
