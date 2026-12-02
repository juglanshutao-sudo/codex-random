"""Exercise real tabs and a server that makes the module worker fail or stop replying."""
import json
import os
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
class Handler(SimpleHTTPRequestHandler):
    fault=None
    def log_message(self,*args): pass
    def do_GET(self):
        if self.path.startswith('/worker.mjs') and Handler.fault:
            data={'parse':b'export const =','message':b'self.onmessage=()=>{throw Error("test failure");}',
                  'silent':b'self.onmessage=()=>{};'}[Handler.fault]
            self.send_response(200);self.send_header('Content-Type','text/javascript');self.send_header('Cache-Control','no-store')
            self.end_headers();self.wfile.write(data);return
        super().do_GET()

def win(page):
    for _ in range(25):
        if page.locator('#turn-title').inner_text()=='You won.':return
        page.locator('#hint').click();page.locator('.suggest').click()
        expect(page.locator('#turn-title')).not_to_have_text('Their bite.')
    raise AssertionError('Campaign win did not finish')

def choose(page,level):
    page.locator('#campaign').click();page.locator('[data-level="'+str(level)+'"]').click()

def tests(browser,url):
    ctx=browser.new_context();a=ctx.new_page();b=ctx.new_page()
    a.goto(url)
    a.evaluate("""localStorage.setItem('bitter-rectangle.1',JSON.stringify({level:0,rows:[5,5,5],moves:[],wins:[3]}))""")
    a.reload();b.goto(url)
    win(a);choose(b,1);win(b)
    choose(a,2);a.locator('[data-r="1"][data-c="1"]').click()
    expect(a.locator('#bite-count')).to_have_text('2')
    a.locator('#restart').click();a.locator('#confirm').click()
    choose(b,4)
    for p in (a,b):
        p.reload();p.locator('#campaign').click()
        marks=p.locator('.level-option b').all_inner_texts()
        assert all(marks[i]=='✓' for i in (0,1,3)),marks
        p.locator('#close').click()
    print('PASS: interleaved wins in two tabs, reverse navigation, restart and V1 badge migration survive both reloads.')
    ctx.close()
    for fault in ('parse','message','silent'):
        Handler.fault=fault
        ctx=browser.new_context();p=ctx.new_page();p.goto(url);p.wait_for_timeout(150)
        p.locator('#hint').click()
        expect(p.locator('#solver-recovery')).to_be_visible(timeout=15000)
        expect(p.locator('#turn-note')).to_contain_text('solver')
        if fault!='silent':
            p.locator('[data-r="2"][data-c="3"]').click()
            expect(p.locator('#solver-recovery')).to_be_visible(timeout=15000)
            expect(p.locator('#bite-count')).to_have_text('1')
            if fault=='parse':
                Handler.fault=None
                p.locator('#retry-solver').click()
            else:
                p.locator('#local-solver').click()
            expect(p.locator('#bite-count')).to_have_text('2')
            expect(p.locator('#turn-title')).to_have_text('Your bite.')
            p.wait_for_timeout(550);expect(p.locator('#bite-count')).to_have_text('2')
            record=p.evaluate("JSON.parse(localStorage.getItem('bitter-rectangle.1'))")
            assert record['moves'][0]==[2,3] and len(record['moves'])==2
        else:
            p.locator('#local-solver').click();expect(p.locator('#hint-box')).to_be_visible()
        print('PASS:',fault,'fault recognized and recovered; preserved opening bite and single reply.' if fault!='silent' else 'unresponsive hint recovered locally.')
        ctx.close()
    Handler.fault=None

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=ROOT))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
            tests(browser,f'http://127.0.0.1:{server.server_port}/');browser.close()
    finally:server.shutdown();server.server_close()
