from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
srv=ThreadingHTTPServer(("127.0.0.1",0),SimpleHTTPRequestHandler)
Thread(target=srv.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{srv.server_port}/examples/before/"
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    for name,w,h in [('desktop',1200,820),('mobile',390,844)]:
        page=browser.new_page(viewport={'width':w,'height':h})
        page.goto(base+'index.html')
        page.locator('li a').first.focus()
        page.keyboard.press('Enter')
        assert page.locator('g:target').count()==1
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=f'evidence/{name}.png')
        page.goto(base+'proof.svg'+'#pair-0')
        assert page.locator('g:target').count()==1
        page.close()
