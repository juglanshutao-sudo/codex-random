from pathlib import Path
from playwright.sync_api import sync_playwright
import json
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
src=Path.cwd()
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(src)))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as api:
    browser=api.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    for phone in (False,True):
        ctx=browser.new_context(viewport={"width":320 if phone else 1280,"height":840},is_mobile=phone,has_touch=phone)
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        def click(s):getattr(page.locator(s),'tap' if phone else 'click')()
        click('#starboard')
        for _ in range(13):click('#left')
        assert page.locator('#offset').inner_text()=='−18 cm' or page.locator('#offset').inner_text()=='-18 cm'
        print('phone' if phone else 'desktop','candidate offset',page.locator('#offset').inner_text(),'prediction',page.locator('#prediction').inner_text(),page.locator('#previewreach').inner_text())
        assert page.locator('#prediction').inner_text()=='Stable preview'
        click('#lower')
        assert page.locator('#reach').inner_text()=='12'
        click('#contracts')
        page.locator('#file').set_input_files({"name":"invalid.json","mimeType":"application/json","buffer":b'{"v":1,"site":0,"seed":117,"moves":[[0,1,1]]}'})
        assert 'Invalid replay' in page.locator('#choiceError').inner_text(timeout=2500) or page.locator('#choiceError').get_by_text('Invalid replay',exact=False).wait_for(timeout=2500) is None
        click('#close')
        page.reload()
        assert page.locator('#count').inner_text()=='1'
        click('#logtab')
        assert 'ballast right' in page.locator('#inspection').inner_text()
        print('geometry width',page.evaluate('({window:innerWidth,document:document.documentElement.scrollWidth})'),'errors',errors)
        assert not errors
        ctx.close()
    browser.close()
server.shutdown()
