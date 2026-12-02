"""Run from the supplied project root with Python Playwright and local Chromium."""
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
import json

def enumerate_chapter(seed, rack):
    routes=[]
    def walk(left,right,live,score,path):
        expanded=False
        for j,index in enumerate(live):
            a,b=rack[index]
            for side,end in [('L',left),('R',right)]:
                if end not in (a,b):
                    continue
                expanded=True
                exposed=b if a==end else a
                neighbor=live[(j+(1 if side=='L' else -1))%len(live)] if len(live)>1 else -1
                remaining=[i for i in live if i not in (index,neighbor)]
                new=(exposed,right) if side=='L' else (left,exposed)
                gain=1+exposed+3*(new[0]==new[1])
                walk(*new,remaining,score+gain,path+[(chr(65+index),side,neighbor,gain)])
        if not expanded:
            routes.append((score,path))
    walk(*seed,list(range(len(rack))),0,[])
    return routes

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

deals=[((2,2),[(2,4),(3,3),(4,6),(0,5),(2,5)]),((1,1),[(2,5),(3,3),(2,6),(1,6),(5,5),(4,6),(1,5)]),((2,4),[(4,4),(0,5),(2,2),(2,6),(0,4),(2,3),(6,6),(5,5),(2,5)])]
server=ThreadingHTTPServer(('127.0.0.1',0),Quiet)
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for width in (1280,320):
        touch=width==320
        page=b.new_page(viewport={'width':width,'height':800},has_touch=touch)
        errs=[]
        page.on('pageerror',lambda err:errs.append(str(err)))
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        activate=lambda sel:getattr(page.locator(sel),'tap' if touch else 'click')()
        for chapter,deal in enumerate(deals):
            activate(f'#ch-{chapter}')
            if chapter==1:
                activate('#tile-D')
                print('same bone, two choices',page.locator('#move-L').inner_text().splitlines(),page.locator('#move-R').inner_text().splitlines())
                assert 'Turns down E' in page.locator('#move-L').inner_text()
                assert 'Turns down C' in page.locator('#move-R').inner_text()
            outcomes=enumerate_chapter(*deal)
            win,line=max(outcomes)
            print(width,chapter+1,'terminals',len(outcomes),'range',min(outcomes)[0],win,'route',line)
            assert int(page.locator('#target').inner_text())==win
            if chapter==2:
                first={p[0][3] for _,p in outcomes}; topgain=max(first)
                best_quick=max(v for v,p in outcomes if p[0][3]==topgain)
                print('opening gains',sorted(first),'best with largest opening',best_quick,'vs unrestricted',win)
                assert best_quick < win
            for depth,(tile,side,neighbor,gain) in enumerate(line):
                possible={}
                for total,route in outcomes:
                    if route[:depth]==line[:depth]:
                        possible.setdefault(route[depth],[]).append(total)
                expected={}
                reachable=max(max(v) for v in possible.values())
                for (a,branch_side,n,g),terminals in possible.items():
                    expected[a+(' left' if branch_side=='L' else ' right')]=[chr(65+n) if n>=0 else '—',f'+{g}',str(max(terminals)),str(reachable-max(terminals))]
                state=page.locator('#score').inner_text(),page.locator('#log').inner_text()
                activate('#compare')
                actual={row[0]:row[1:] for row in page.locator('.branches tbody tr').evaluate_all("(rows)=>rows.map(r=>Array.from(r.children,c=>c.innerText))")}
                assert actual==expected,(actual,expected)
                dims=page.locator('dialog').evaluate("d=>({w:d.clientWidth,scroll:d.scrollWidth,screen:window.innerWidth, visibleLast:d.querySelector('tr:last-child td:last-child').getBoundingClientRect().right<=innerWidth})")
                assert dims['visibleLast'],dims
                print('comparison',width,chapter+1,'prefix',depth,'branches',actual,'layout',dims)
                activate('#close')
                assert state==(page.locator('#score').inner_text(),page.locator('#log').inner_text())
                assert page.evaluate("document.activeElement.id")=='compare'

                if touch: activate('#tile-'+tile)
                else: page.keyboard.press(tile)
                btn=page.locator('#move-'+side).inner_text()
                assert f'+{gain}' in btn and (('Turns down '+chr(65+neighbor)) if neighbor>=0 else 'no sacrifice') in btn
                if touch: activate('#move-'+side)
                else: page.keyboard.press('ArrowLeft' if side=='L' else 'ArrowRight')
            assert page.locator('#score').inner_text()==str(win)
            assert page.locator('#log tbody tr').count()==len(line)
            activate('#undo'); activate('#redo')
            activate('#review-hand')
            assert int(page.locator('#score').inner_text())==0
            for i,row in enumerate(line,1):
                activate('#next-step')
                assert int(page.locator('#score').inner_text())==sum(z[-1] for z in line[:i])
            activate('#back-step'); activate('#leave-review')
            activate('#desk')
            doc=json.loads(page.locator('#replay-code').input_value())
            doc['moves']=[doc['moves'][0],{'tile':chr(65+line[0][2]),'side':'L'}]
            page.locator('#replay-code').fill(json.dumps(doc));activate('#load-replay')
            assert 'burned' in page.locator('#import-error').inner_text()
            activate('#close')
            page.reload()
            assert int(page.locator('#score').inner_text())==win
            dims=page.evaluate('({view:innerWidth,width:document.documentElement.scrollWidth,chain:document.querySelector("#chain").scrollWidth,chainVisible:document.querySelector("#chain").clientWidth})')
            print('reload, undo/redo, replay, rejected burned tile. layout',dims)
        print('uncaught browser errors',errs)
        page.close()
    b.close()
