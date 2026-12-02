import json
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1] / 'products'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_): pass

with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=root)) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:' + str(server.server_port) + '/'
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    p = browser.new_page(viewport={'width':390,'height':844}, has_touch=True,is_mobile=True)
    p.goto(base + 'jury-carousel--7ef6--p13/')
    print('P13 phone initial commit y',p.locator('#commit').bounding_box()['y'])
    def jury_code(code):
        p.locator('#replay').click()
        p.locator('#code').fill(code)
        p.locator('#loadcode').click()
        return p.locator('#tally').inner_text(), p.locator('.seat strong').all_inner_texts()
    late = jury_code('JC1.2.001')
    early = jury_code('JC1.2.010')
    assert late[1]==early[1] and late[0]!=early[0]
    print('P13 same seats, late and early swap',late,early)
    p.select_option('#level','0')
    p.locator('#ccw').tap()
    print('P13 before switching programme',p.locator('#commit').inner_text(),p.url.split('#')[-1])
    p.select_option('#level','1')
    p.select_option('#level','0')
    print('P13 back at original programme',p.locator('#commit').inner_text(),p.url.split('#')[-1])
    p.goto(base+'hinge-lantern--7ef6--p14/')
    print('P14 phone initial exchange and capture y',*[p.locator(s).bounding_box()['y'] for s in ('#swap','#capture')])
    def pose():
        with p.expect_download() as d: p.locator('#save').tap()
        return json.loads(Path(d.value.path()).read_text())['current']
    orig=pose()
    p.locator('#swap').tap()
    changed=pose()
    assert sorted(orig['tree']) != sorted(changed['tree'])
    p.locator('#capture').tap()
    p.locator('#cube').tap()
    reset=pose()
    assert sorted(reset['tree'])==sorted(orig['tree'])
    p.locator('#cues button').last.tap()
    restored=pose()
    assert restored==changed
    print('P14 already-selected form resets tree; captured cue restores it',orig['tree'],changed['tree'],reset['tree'])
    browser.close()
    server.shutdown()
