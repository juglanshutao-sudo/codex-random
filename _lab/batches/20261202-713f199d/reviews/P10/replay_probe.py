import pathlib,sys
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
from playwright.sync_api import sync_playwright
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=sys.argv[1]))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(viewport={'width':390,'height':844});p.goto('http://127.0.0.1:'+str(server.server_port)+'/index.html')
 print('Initial legal choices',p.locator('[data-act]').count())
 p.locator('[data-act]').first.click();p.wait_for_function("document.querySelector('#progress').textContent.includes('2 / 2')")
 print('After computer reply',p.locator('#progress').inner_text())
 p.locator('#back').click();p.reload();print('Replay survives reload',p.locator('#progress').inner_text())
 p.locator('#navStudy').click();p.locator('#openStudy').click();p.locator('[data-cell="35"]').click()
 print('Study destinations',p.locator('[data-act]').evaluate_all("(els)=>els.map(e=>[e.dataset.cell,e.dataset.act])"))
 p.locator('#navPlay').click();print('Return from study',p.locator('dialog').inner_text()[:200] if p.locator('dialog').is_visible() else p.locator('#progress').inner_text())
 print('horizontal overflow',p.evaluate('document.documentElement.scrollWidth-innerWidth'));b.close()
