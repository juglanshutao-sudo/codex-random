from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
import json, sys
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):pass
dest=Path(__file__).parent
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=sys.argv[1])) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    root='http://127.0.0.1:'+str(server.server_port)+'/'
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':960});p.goto(root)
    h=p.locator('.budget').inner_text();a=p.locator('.segment[aria-pressed=true]').all_inner_texts()
    p.locator('#ask').dblclick()
    after=p.locator('.budget').inner_text()
    p.locator('#nav-evidence').click()
    votes=p.locator('.log li').all_inner_texts()
    p.goto(root+'?folio=16073')
    p.locator('#nav-evidence').click();p.locator('summary').click()
    p.locator('#next-page').focus()
    seq=[]
    for key in ('Enter','Enter','Enter'):
        p.keyboard.press(key)
        seq.append([p.locator('.pager span').text_content(),p.evaluate('document.activeElement.id')])
    out={'doubleClick':{'budgetBefore':h,'selected':a,'budgetAfter':after,'minutes':votes},'forwardKeyboardPager':seq}
    (dest/'probe.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
    browser.close()
