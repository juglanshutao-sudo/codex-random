"""Reproduce the two-tab loss, then exercise optimistic same-order conflict handling."""
import os, sys, threading, time
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
class Silent(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
def ready(page):
    page.wait_for_function("""document.querySelector('main').getAttribute('aria-busy') !== 'true'""")
base=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Silent,directory=str(base)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'
def select(page,i):
    page.locator('#catalog').click()
    page.locator(f'[data-order="{i}"]').click()
def enter(page,a):
    page.locator(f'[data-choice="{a}"]').click()
    page.locator('#advance').click()
    ready(page)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
    ctx=browser.new_context()
    p,q=ctx.new_page(),ctx.new_page()
    p.goto(url);q.goto(url)
    select(p,1);enter(p,1)
    select(q,2);enter(q,0)
    p.reload();select(p,1)
    record=p.locator('#record').inner_text()
    print('Order 02 after both pages edited different orders:',record,flush=True)
    assert '已记录 1 拍' in record
    select(q,2)
    assert '已记录 1 拍' in q.locator('#record').inner_text()
    select(p,0);select(q,0)
    enter(p,2)
    enter(q,0)
    q.wait_for_function('document.querySelector("#notice").textContent.includes("另一标签")')
    assert '已记录 1 拍' in q.locator('#record').inner_text()
    assert '2 / 4' in q.locator('#pulse').inner_text()
    enter(q,0)
    p.locator('#restart').click()
    ready(p)
    p.wait_for_function('document.querySelector("#notice").textContent.includes("另一标签")')
    assert '已记录 2 拍' in p.locator('#record').inner_text()
    p.locator('#restart').click()
    ready(p)
    assert '等待第一拍' in p.locator('#record').inner_text()
    print('PASS · different orders both persist; a stale advance and a stale restart both adopt the newer same-order state; confirmed retry can restart.')
    # Both tabs render the same revision and submit at the same wall-clock
    # deadline. No assumptions about which tab wins the write transaction.
    select(p,0);select(q,0)
    p.locator('[data-choice="2"]').click()
    q.locator('[data-choice="0"]').click()
    deadline=int(time.time()*1000)+600
    for page in (p,q):
        page.evaluate("""t=>{setTimeout(()=>document.querySelector('#advance').click(),Math.max(0,t-Date.now()))}""",deadline)
    for page in (p,q):
        page.wait_for_function("document.querySelector('#record').textContent.includes('已记录 1 拍')")
    messages=[page.locator('#notice').inner_text() for page in (p,q)]
    assert sum('另一标签页' in msg for msg in messages)==1,messages
    assert p.locator('#pulse').inner_text()==q.locator('#pulse').inner_text()
    print('PASS · two same-deadline submissions at one revision produce exactly one accepted turn, one conflict, and the same state in both tabs.')
    browser.close()
