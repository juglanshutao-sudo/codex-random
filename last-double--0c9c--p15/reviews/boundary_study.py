"""Probe the exact-study entry at 15, 14, 2 and 1 remaining edges on a fresh 3x3 match."""
from functools import lru_cache,partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
def sides(c,r):
    a,b=chr(65+c),chr(66+c)
    return {f'{a}{r}–{b}{r}',f'{a}{r+1}–{b}{r+1}',f'{a}{r}–{a}{r+1}',f'{b}{r}–{b}{r+1}'}
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as srv,sync_playwright() as pw:
    Thread(target=srv.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1250,'height':900})
    page.goto(f'http://127.0.0.1:{srv.server_port}/')
    page.locator('#new').click();page.locator('#setting').select_option('classic')
    page.locator('#players').select_option('local');page.locator('#start').click()
    for left in range(24,0,-1):
        if left in (15,1):assert not page.locator('#compare').is_visible()
        if left in (14,2):
            assert page.locator('#compare').is_visible()
            labels=[x.removeprefix('Draw ') for x in page.locator('#board button').evaluate_all('(es)=>es.map(e=>e.getAttribute("aria-label"))')]
            boxes=[sum(1<<i for i,label in enumerate(labels) if label in sides(c,r)) for c in range(3) for r in range(1,4)]
            adjacent=[[m for m in boxes if m&(1<<i)] for i in range(len(labels))]
            @lru_cache(None)
            def optimum(rem):
                return max((move(rem,i) for i in range(len(labels)) if rem&(1<<i)),default=0)
            def move(rem,i):
                bit=1<<i;gain=sum((m&rem)==bit for m in adjacent[i]);rest=optimum(rem^bit)
                return gain+rest if gain else -rest
            full=(1<<left)-1;score=[int(page.locator('#s'+str(i)).inner_text()) for i in range(2)]
            who=int('Clay' in page.locator('#turn').inner_text())
            remaining=9-sum(score);live=page.locator('#step').inner_text()
            page.locator('#compare').click()
            for i,label in enumerate(labels):
                page.get_by_role('combobox',name='Line A first edge').select_option(label=label)
                future=(remaining+move(full,i))//2
                projected=score[:];projected[who]+=future;projected[1-who]+=remaining-future
                assert page.locator('.projection').first.text_content()=='Final  '+' – '.join(map(str,projected))
            page.locator('#close').click();assert page.locator('#step').inner_text()==live
            print(f'{left} remaining: all {left} projected scores match independent 3x3 box-mask tree; live cursor preserved.')
        page.locator('#board button').first.click()
    print('15 and 1 remaining: study unavailable as specified.')
    browser.close()
