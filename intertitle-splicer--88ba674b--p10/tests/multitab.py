"""Real two-tab lost-update and resolution regression on a shared Chromium origin."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import os
import argparse
from threading import Thread
from playwright.sync_api import sync_playwright, expect
from browser import Quiet,ROOT

def locate(p,film,slot):
    p.locator('#film').select_option(film)
    p.locator(f'[data-slot="{slot}"]').click()
def write(p,text):
    p.locator('[data-mode="new"]').click()
    p.locator('#custom').fill(text)
def read(p,film,slot):
    p.reload();locate(p,film,slot)
    return p.locator('#custom').input_value() if p.locator('#custom').count() else None

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--capture',action='store_true');capture=parser.parse_args().capture
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT))) as server,sync_playwright() as pw:
        Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://127.0.0.1:{server.server_port}/index.html'
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        for film,slot in [('roof',0),('harbour',1)]:
            for order in ['AB','BA']:
                ctx=browser.new_context();a=ctx.new_page();b=ctx.new_page()
                for p in (a,b):p.goto(url)
                locate(a,'harbour',0);locate(b,film,slot)
                for who in order:write(a if who=='A' else b,who+'页新修')
                actual=(read(a,'harbour',0),read(b,film,slot))
                print('A=harbour/1 B='+film+'/'+str(slot+1)+' order='+order+' recovered='+repr(actual),flush=True)
                assert actual==('A页新修','B页新修')
                ctx.close()
        ctx=browser.new_context();a=ctx.new_page();b=ctx.new_page()
        for p in (a,b):p.goto(url)
        write(a,'甲页保留稿');write(b,'乙页保留稿')
        for p in (a,b):
            p.reload();p.locator('[data-versions]').click()
            expect(p.locator('#dlg')).to_contain_text('甲页保留稿')
            expect(p.locator('#dlg')).to_contain_text('乙页保留稿')
            if p==a and capture:p.screenshot(path=str(ROOT/'evidence'/'draft-conflict.png'))
            p.keyboard.press('Escape')
        a.locator('[data-versions]').click()
        a.locator('.version-choice').filter(has_text='乙页保留稿').locator('button').click()
        for p in (a,b):assert read(p,'harbour',0)=='乙页保留稿' and p.locator('[data-versions]').count()==0
        print('Concurrent edits of one slot retained both labeled drafts across reloads; explicitly choosing B converged on both pages.')
        ctx.close();ctx=browser.new_context();p=ctx.new_page()
        p.goto(url);p.evaluate("localStorage.setItem('intertitle-splicer-v1',JSON.stringify({version:1,current:'harbour',reels:{harbour:[{mode:'new',text:'旧稿如初'},{mode:'archive',draft:1,word:1,source:1}]}}))")
        p.reload();expect(p.locator('#custom')).to_have_value('旧稿如初')
        p.locator('[data-slot="1"]').click();expect(p.locator('#form')).to_contain_text('我留在岸上，船尾收下这只邮袋。')
        expect(p.locator('#source')).to_have_value('2');assert p.locator('[data-draft][aria-pressed="true"]').count()==0
        p.locator('[data-draft="1"]').click();p.reload();p.locator('[data-slot="1"]').click()
        expect(p.locator('#form')).to_contain_text('旧版底稿留存');expect(p.locator('[data-draft="1"]')).to_have_attribute('aria-pressed','true')
        print('Real V1 storage migration: old handwritten text, document identity and superseded wording survived reload; changed draft required explicit rereading.')
        browser.close();server.shutdown()
if __name__=='__main__':main()
