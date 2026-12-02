from pathlib import Path
from playwright.sync_api import sync_playwright
import json,sys
root=Path.cwd();out=Path('/tmp/review-p11/P12-final')
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
server=ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler)
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    pg=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce')
    pg.goto(f'http://127.0.0.1:{server.server_port}/index.html')
    pg.locator('#source').fill('we heard '+'b'*30+'a'+'b'*33+' far out.')
    pg.locator('#name').fill('A')
    pg.locator('#wings').select_option('0')
    pg.locator('.pull').press('Enter')
    width=lambda:pg.evaluate('({doc:document.documentElement.scrollWidth, screen:innerWidth, scrollbox:document.querySelector(".poem-scroll").scrollWidth})')
    before=width()
    pg.locator('.line').first.press('Enter')
    after=width()
    print('64-char token',before,after,'trace=',pg.locator('#trace mark').inner_text())
    pg.screenshot(path=out/'long-trace.png',full_page=True)
    pg.locator('#source').fill('red a blue. '*32)
    pg.locator('#name').fill('A'*32)
    pg.locator('.pull').click()
    pg.locator('[data-rule="both"]').click()
    assert pg.locator('.line').count()==64
    pg.pdf(path=out/'long.pdf',prefer_css_page_size=True,print_background=True)
    with pg.expect_download() as dl:pg.locator('#save').click()
    saved=Path(dl.value.path()).read_text()
    assert len([s for s in saved.splitlines() if s.strip()=='A'])==64
    print('long compare download:',len(saved),'bytes')
    pg.set_viewport_size({'width':1280,'height':850})
    pg.locator('#name').fill('AB');pg.locator('#source').fill('Aad, Bbb! At issue.');pg.locator('.pull').click()
    pg.locator('[data-rule="50"]').click()
    pg.locator('.line').nth(1).press('Enter')
    print(pg.locator('#trace').inner_text())
    print('browser',b.version)
    b.close()
