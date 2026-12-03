"""V2 product review regression. Verify a prior witness before stamping twice."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
def server():
    s=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
    Thread(target=s.serve_forever,daemon=True).start()
    return s

def deal(page, seed):
    page.click('#new')
    page.locator('#seed').fill(str(seed))
    page.get_by_role('button',name='开始牌局').click()

def check(page):
    deal(page,730412)
    page.select_option('#rule',label='同纹相引')
    page.click('#claim')
    old=page.locator('#known-conflict').inner_text()
    assert '开局牌例' in old and '主线第' in old
    page.click('#back')
    assert page.locator('#seals').inner_text()=='2'
    page.click('#claim');page.click('#confirm')
    witness=page.locator('.tape strong').inner_text()
    page.click('#revise');page.click('#claim')
    feedback=page.locator('#known-conflict').inner_text()
    assert '裁判反例' in feedback and witness in feedback
    print('首次确认：',old,'\n再次提交：',feedback)
    page.click('#confirm')
    assert page.get_by_role('heading',name='裁定印已用尽').is_visible()
    print('允许自愿连续盖印，取消不扣印，重复盖印两次正确进入败局。')

if __name__=='__main__':
    s=server()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        page=b.new_page()
        page.goto(f'http://127.0.0.1:{s.server_port}/')
        check(page)
        b.close()
    s.shutdown()
