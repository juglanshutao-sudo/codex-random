"""Same-tab fragments, history, interruption of both playback modes, recovery."""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root)) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/'
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    p=b.new_page(reduced_motion='reduce')
    errors=[]
    p.on('pageerror',lambda err:errors.append(str(err)))
    p.goto(url)
    p.locator('#release').click()
    assert p.locator('#log details').count()==1
    p.locator('[data-action="A1"]').click()
    p.goto(url+'#T1-3-ax.0.b3')
    p.locator('#modal[open] .score-big').wait_for(timeout=2500)
    assert p.locator('#level').input_value()=='2'
    assert p.locator('#share').input_value().endswith('T1-3-ax.0.b3')
    p.go_back()
    p.locator('#undo').wait_for()
    assert p.locator('#level').input_value()=='0' and p.locator('#log details').count()==1
    p.go_forward()
    p.locator('#modal[open] .score-big').wait_for()
    p.goto(url+'#T1-2-0.0.0')
    assert p.locator('#level').input_value()=='1'
    assert int(p.locator('.score-big').inner_text())<60
    p.emulate_media(reduced_motion='no-preference')
    p.locator('#playagain').click()
    p.locator('.piece.hit, .piece.stop').first.wait_for()
    p.go_back()
    p.wait_for_timeout(900)
    assert p.locator('#level').input_value()=='2' and p.locator('.score-big').inner_text()=='60'
    p.go_back();p.locator('#undo').wait_for()
    p.locator('#release').click()
    p.locator('.piece.hit, .piece.stop').first.wait_for()
    p.goto(url+'#T1-2-0.0.0')
    p.wait_for_timeout(900)
    assert p.locator('#level').input_value()=='1' and p.locator('#log details').count()==3
    p.go_back()
    p.locator('#undo').wait_for()
    assert p.locator('#log details').count()==1
    p.goto(url+'#T1-3-b9.0.0')
    assert '读取失败' in p.locator('#plantext').inner_text()
    assert p.evaluate('location.hash')==''
    p.reload();p.locator('#undo').wait_for()
    assert p.locator('#log details').count()==1
    assert not errors,errors
    print('Same-tab shared links; back/forward with pending moves; interrupted live tide and replay; invalid hash and reload: PASS')
    b.close()
