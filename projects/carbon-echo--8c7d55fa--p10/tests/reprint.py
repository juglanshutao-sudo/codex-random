"""Reopen the included artist's file and verify each downloaded plate against its recorded digest."""
import hashlib
import json
import os
import shutil
import threading
from http.server import ThreadingHTTPServer
from browser import ROOT, QuietHandler
from playwright.sync_api import sync_playwright

evidence=ROOT/'evidence'
expected=json.loads((evidence/'browser-results.json').read_text())
with ThreadingHTTPServer(('127.0.0.1',0),QuietHandler) as server, sync_playwright() as p:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
    page=browser.new_page()
    page.goto('http://127.0.0.1:'+str(server.server_port))
    page.locator('#file').set_input_files(evidence/'pressure-ladder.carbon.json')
    page.locator('dialog button[value=ok]').click()
    page.wait_for_function("document.querySelector('#title').value==='四级试压'")
    for i,wanted in enumerate(expected['png_sha256']):
        page.locator('.plate').nth(i).click()
        with page.expect_download() as d:
            page.locator('#export').click()
        actual=hashlib.sha256(d.value.path().read_bytes()).hexdigest()
        print(f'Plate {i+1}: {actual}')
        assert actual==wanted, f'PNG bytes differ on Chromium {browser.version}; recorded {expected["engine"]}'
    browser.close()
    server.shutdown()
