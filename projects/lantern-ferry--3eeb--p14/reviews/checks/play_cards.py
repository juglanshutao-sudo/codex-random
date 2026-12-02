"""Play three independently solved cards and restore the final replay on a fresh tab."""
import json,sys
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1])
cards=json.loads(Path(sys.argv[2]).read_text())
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':390,'height':844},accept_downloads=True,has_touch=True,is_mobile=True)
    page.goto(url)
    result=[]
    for ix in [3,12,35]:
        c=cards[ix]
        page.locator('#routesBtn').click()
        assert page.locator('.atlasRow button').count()==36
        page.get_by_role('button',name=c['title'],exact=True).click()
        assert page.locator('#title').inner_text()==c['title']
        for mask in c['route']:
            if mask:
                for i in range(mask.bit_length()):
                    if mask>>i&1: page.locator(f'[data-person="{i}"]').tap()
                page.locator('#sail').click()
            else: page.locator('#wait').click()
        assert '全员抵岸' in page.locator('#forecast').inner_text()
        result.append([c['title'],c['route']])
    with page.expect_download() as dl: page.locator('#exportBtn').click()
    payload=Path(dl.value.path()).read_bytes()
    saved=json.loads(payload)
    assert saved['route']==cards[35]['id'] and saved['moves']==cards[35]['route']
    fresh=browser.new_page()
    fresh.goto(url)
    fresh.locator('#file').set_input_files(dict(name='r.json',mimeType='application/json',buffer=payload))
    fresh.locator('dialog .confirm').click()
    assert fresh.locator('#title').inner_text()==cards[35]['title'] and '全员抵岸' in fresh.locator('#forecast').inner_text()
    print(json.dumps({'played':result,'restored':saved['route']},ensure_ascii=False))
    browser.close()
