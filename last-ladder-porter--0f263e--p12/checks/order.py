"""Compare every adjacent swap of the eight solved boards to a separate pair model, then exercise its interface."""
from functools import partial
from http.server import ThreadingHTTPServer
from itertools import pairwise
from pathlib import Path
from threading import Thread
import sys
import shutil
from playwright.sync_api import sync_playwright
from play import ROOT, QuietHTTP, operate
from prove import boards, enumerate_boards


def tracked(board, plan, order):
    gates=[[l,l+1][::-1 if bit else 1] for l,bit in zip(board['rungs'],plan)]
    arrivals={}
    actions={}
    for who in order:
        x=board['entries'][who]
        for i,g in enumerate(gates):
            did=x==g[0]
            actions[who,i]=did
            if did:
                x=g[1]
                g.reverse()
        arrivals[who]=x
    return arrivals, actions


def main(out):
    out.mkdir(exist_ok=True,parents=True)
    with ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHTTP,directory=str(ROOT))) as srv,sync_playwright() as pw:
        Thread(target=srv.serve_forever,daemon=True).start()
        b=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
        page=b.new_page(viewport={'width':1300,'height':900})
        url=f'http://127.0.0.1:{srv.server_port}/'
        page.goto(url)
        checked=0
        unchanged=0
        for i,(board,proof) in enumerate(zip(boards,enumerate_boards())):
            order=list(range(len(board['entries'])))
            plan=proof['solution']
            original,origAct=tracked(board,plan,order)
            for left,right in pairwise(order):
                switched=order.copy()
                switched[left],switched[right]=right,left
                compare,acts=tracked(board,plan,switched)
                report=page.evaluate('([i,p,j])=>compareNeighbours(CASES[i],p,j)',[i,plan,left])
                assert report['order']==switched
                assert [(q['id'],q['actual'],q['alternative']) for q in report['identities']]==[(id,original[id],compare[id]) for id in order]
                first=next(((id,r) for id in switched for r in range(len(board['rungs'])) if origAct[id,r]!=acts[id,r]),None)
                w=report['witness']
                assert (None if w is None else (w['id'],w['changed']['rung']))==first
                checked+=1
                unchanged+=int(compare==original)
        print(f'{checked} adjacent-order comparisons matched independently by name, exit and earliest changed crossing; {unchanged} preserved all exits.')
        def demo(p):
            operate(p.locator('[data-r="0"]'))
            operate(p.locator('#step'))
            p.locator('#inspection summary').click()
            assert 'Ada' in p.locator('#memoryRows').inner_text() and p.locator('#swapWait').is_visible()
            assert p.locator('#memoryRows td').all_text_contents()==['A → B','→ / ←','Reversed']
            operate(p.locator('#step'))
            p.locator('#compareLaunch').click()
            assert 'Kit' in p.locator('#witness').inner_text() and 'R1' in p.locator('#witness').inner_text()
            assert p.locator('#swappedRows tr').nth(1).inner_text().split()==['Kit','A','B','Changed']
            assert p.locator('#total').inner_text()=='2 / 2'
            assert p.locator('#memoryRows td').all_text_contents()[-3:]==['B → A','← / →','Reversed']
        demo(page);page.evaluate('scrollTo(0,0)');page.screenshot(path=out/'order-desktop.png',full_page=True)
        mob=b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=1)
        m=mob.new_page();m.goto(url);demo(m)
        m.locator('#inspection').scroll_into_view_if_needed()
        m.screenshot(path=out/'order-mobile.png',full_page=True)
        assert m.evaluate('document.documentElement.scrollWidth===innerWidth')
        # Validate selecting a later pair and a different rung at a real later service.
        page.locator('#boardSelect').select_option('2')
        for r in [0,1]:operate(page.locator(f'[data-r="{r}"]'))
        for _ in range(12):operate(page.locator('#step'))
        page.locator('#compareLaunch').click();page.locator('#pair').select_option('2');page.locator('#memoryRung').select_option('2')
        assert page.locator('#swapQueue').inner_text()=='Ada → Kit → Otto → Noor'
        assert page.locator('#memoryRows tr').count()==4 and page.locator('#total').inner_text()=='12 / 12'
        operate(page.locator('#back'));assert not page.locator('#swap').is_visible()
        print('Browser confirmed partial ledger, original finish, changed Kit exit B after swap, unchanged canonical state, later pair/rung selector, re-lock after rewinding; desktop and mobile captures.')
        b.close();srv.shutdown()


if __name__=='__main__':
    main(Path(sys.argv[1]))
