"""Independent coordinate-based reference tree and ordinary browser operations."""
from functools import lru_cache,partial
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
from itertools import product

root=Path(__file__).resolve().parents[1]
labels=[f'{c}{r}–{c}{r+1}' for r in [1,2] for c in 'ABCDE' if r==2 or c in 'DE']
boxes=[frozenset(i for i,name in enumerate(labels) if name[1]==str(r) and name[0] in (c,chr(ord(c)+1))) for r,c in product((1,2),'ABCD')]
def capture(rem,i): return sum(i in box and rem.intersection(box)=={i} for box in boxes)
@lru_cache(None)
def best(rem):
    if not rem:return (0,None)
    return max((value(rem,i),i) for i in rem)
def value(rem,i):
    gain=capture(rem,i)
    rest=best(rem-{i})[0]
    return gain+rest if gain else -rest
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))) as srv,sync_playwright() as pw:
    Thread(target=srv.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
    page.goto(f'http://127.0.0.1:{srv.server_port}/')
    page.locator('#new').tap();page.locator('#players').select_option('local');page.locator('#start').tap()
    rem0=frozenset(range(7))
    assert [value(rem0,i) for i in range(2)]==[-2,2]
    for branch,first in enumerate((0,1)):
        if branch:
            for _ in range(7): page.locator('#prev').tap()
            assert page.locator('#s0').inner_text()=='02' and page.locator('#s1').inner_text()=='00'
            assert page.locator('#board button:enabled').count()==0
            page.locator('#branch').tap()
        rem=rem0
        who=0;score=[2,0];sequence=[]
        for k in range(7):
            i=first if not k else best(rem)[1];gain=capture(rem,i)
            page.get_by_role('button',name='Draw '+labels[i],exact=True).tap()
            score[who]+=gain;who=who if gain else 1-who
            rem=rem-{i};sequence.append((labels[i],gain))
            assert [int(page.locator('#s'+str(j)).inner_text()) for j in range(2)]==score
            if rem:
                assert page.locator('#turn').inner_text().startswith(['Moss','Clay'][who])
        expected=[4,4] if branch==0 else [6,2]
        assert score==expected
        page.reload();assert page.locator('#step').inner_text()=='7 / 7'
        assert page.locator('#turn').inner_text()==('Drawn match' if branch==0 else 'Moss wins')
        print(f'{labels[first]}: expected / reached {score}, sequence {sequence}')
    assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
    browser.close()
