from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import sys, json, shutil, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
folder=Path(sys.argv[1])
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(folder))) as http, sync_playwright() as pw:
    threading.Thread(target=http.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    origin=f'http://127.0.0.1:{http.server_port}'
    ctx=browser.new_context()
    a,b=ctx.new_page(),ctx.new_page()
    for pg in (a,b): pg.goto(origin)
    def cell(pg,i):return pg.locator(f'[data-cell="{i}"]')
    def level(pg,i):return pg.locator(f'[data-level="{i}"]')
    status=lambda p:p.locator('#status').inner_text()
    progress=lambda p:p.locator('#progress').inner_text()
    def coord(i):return str(i).zfill(2)
    for i in (1,2,3):cell(a,i).click()
    assert '合格' in a.locator('[data-region="0"]').inner_text()
    cell(a,4).click()
    cell(a,2).click()
    assert 'A 区地块断开' in status(a)
    assert 'B 区地块断开' in status(a)
    print('transfer middle of territory:',status(a),flush=True)
    cell(a,2).press('Control+z')
    assert '合格' in a.locator('[data-region="0"]').inner_text()
    assert progress(a)=='已划 6 / 12 格'
    cell(a,2).press('ArrowUp')
    assert a.evaluate('document.activeElement.dataset.cell')=='2'
    cell(a,2).press('ArrowRight')
    a.keyboard.press('ArrowRight')
    assert a.evaluate('document.activeElement.dataset.cell')=='3'
    print('undo after transfer, upper/right keyboard edge: passed',flush=True)
    level(a,1).click()
    level(a,0).click()
    assert progress(a)=='已划 6 / 12 格'
    level(b,2).click()
    a.reload()
    level(a,0).click()
    print('two tabs on same origin, previously saved map after changing map in the other tab:',progress(a),flush=True)
    assert progress(a)=='已划 6 / 12 格'
    level(b,0).click()
    cell(b,8).click()
    a.wait_for_function("document.getElementById('progress').textContent.includes('7 / 12')")
    assert a.locator('#undo').is_disabled()
    print('second tab edit propagated and prior undo cleared',flush=True)
    a.set_viewport_size({'width':320,'height':690})
    level(a,3).click()
    measures=a.evaluate("""() => {let cells=[...document.querySelectorAll('.cell')],regions=[...document.querySelectorAll('.region')];return {client:innerWidth,scroll:document.documentElement.scrollWidth,minCell:Math.min(...cells.map(b=>b.getBoundingClientRect().width)),scrollY,regions:regions.map(b=>[b.getBoundingClientRect().height,b.scrollWidth,b.clientWidth])}}""")
    print('small width:',json.dumps(measures),flush=True)
    assert measures['client']==measures['scroll']
    noc=browser.new_context()
    noc.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new DOMException('Storage disabled','SecurityError')}})")
    dis=noc.new_page();dis.goto(origin)
    cell(dis,1).click()
    assert progress(dis)=='已划 4 / 12 格'
    assert '本次操作' in status(dis)
    print('disabled persistence allows play and displays notice',flush=True)
    browser.close()
