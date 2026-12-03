"""Open the standalone reader locally. Capture the real reader."""
from pathlib import Path
import json, sys
from playwright.sync_api import sync_playwright,expect
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
out=Path('evidence'); version=sys.argv[1] if len(sys.argv)>1 else 'v1'
with ThreadingHTTPServer(('127.0.0.1',0),Quiet) as server, sync_playwright() as p:
    Thread(target=server.serve_forever,daemon=True).start()
    b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':1440,'height':1000},device_scale_factor=1)
    page=ctx.new_page(); errors=[]; page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto(f'http://127.0.0.1:{server.server_port}/'); page.evaluate('document.fonts.ready');page.screenshot(path=out/f'{version}-desktop.png')
    mobile=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1).new_page()
    mobile.goto(page.url); mobile.evaluate('document.fonts.ready'); mobile.screenshot(path=out/f'{version}-mobile.png')
    assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
    def act(id):page.locator('[data-to="'+id+'"]').click()
    def back():
        page.locator('#undo').click();page.locator('#accept').click();page.wait_for_selector('#modal',state='hidden')
    act('ledger');back();act('shop');back();act('teacher');act('correct')
    expect(page.locator('#chapter')).to_have_text('六人到岸。')
    assert page.locator('#counter').inner_text()=='0 / 2 联'
    assert page.locator('#factCount').inner_text()=='3 件'
    url=page.url;page.close();page=ctx.new_page();page.goto(url)
    expect(page.locator('#chapter')).to_have_text('六人到岸。')
    assert page.locator('#counter').inner_text()=='0 / 2 联'
    page.screenshot(path=out/f'{version}-ending.png')
    page.locator('#restart').click();page.locator('#accept').click()
    expect(page.locator('#chapter')).to_have_text('那一栏，写着零。')
    assert not errors
    print(json.dumps({'version':version,'chromium':b.version,'route':['ledger','rewind','shop','rewind','teacher','correct'],'reopenedInNewTab':True,'restart':True,'mobileOverflow':False,'pageErrors':errors},ensure_ascii=False,indent=2))
    b.close()
