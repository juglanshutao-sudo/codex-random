"""Independent public-control browser checks against a local, immutable archive."""
import json, sys, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(sys.argv[1]).resolve()
dest = Path(__file__).resolve().parent
report = {}
errors=[]
remote=[]
def point(p, n): return p.locator('[data-point="'+n+'"]')
def read(p,id): return p.locator('#'+id).text_content()
def focus(p):
    return p.evaluate("() => [document.activeElement.tagName, document.activeElement.dataset.point || document.activeElement.id || document.activeElement.textContent.slice(0,30)]")
def dark(p):
    return sorted(p.locator('#points button:has(.dark)').evaluate_all("bs=>bs.map(b=>b.dataset.point)"))
def board(p):
    return p.locator('#points button').evaluate_all("bs=>bs.map(b=>b.querySelector('.dark') ? 'B' : b.querySelector('.light') ? 'I' : '.').join('')")
def shot(p,name): p.screenshot(path=dest/(name+'.png'),full_page=True)
class Files(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(Files,directory=str(root))) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    origin='http://127.0.0.1:'+str(server.server_port)
    url=origin+'/index.html' 
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    print('Chromium:',b.version,flush=True)
    for mode, opts in [('desktop',dict(viewport={'width':1280,'height':900})),('touch',dict(viewport={'width':360,'height':640},device_scale_factor=1,has_touch=True,is_mobile=True))]:
        p=b.new_page(**opts)
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:remote.append(r.url) if not r.url.startswith(origin+'/') else None)
        p.goto(url)
        if mode=='desktop':
            p.get_by_role('button',name='Playing rules').click()
            p.keyboard.press('Escape')
            # From the rules opener: native Tab into edition selector, then board.
            p.keyboard.press('Tab'); p.keyboard.press('Tab')
            assert focus(p)[1]=='d3', focus(p)
            p.keyboard.press('ArrowRight'); p.keyboard.press('Space')
            before=dark(p)
            assert read(p,'action-title')=='Choose a capture'
            options=[]
            for control in p.locator('.move-choice').all():
                control.focus()
                options.append([control.inner_text(),p.locator('.threat').evaluate_all("bs=>bs.map(b=>b.dataset.point)")])
            p.keyboard.press('Shift+Tab')
            p.keyboard.press('Enter')
            assert dark(p)==['b2','c3','f2']
            path_focus=[focus(p)]
            p.keyboard.press('ArrowUp')
            path_focus.append(focus(p))
            p.keyboard.press('Tab')
            path_focus.append(focus(p))
            p.keyboard.press('Shift+Tab')
            path_focus.append(focus(p))
            report['keyboard']={'choices':options,'afterApproach_ArrowUp_Tab_ShiftTab':path_focus}
            # Now continue with pointer. Review intermediate state, try a move there, return live.
            point(p,'d4').click()
            p.locator('#prev').click()
            old=board(p)
            point(p,'e5').click()
            assert old==board(p)
            p.locator('#live').click()
            point(p,'e5').click()
            assert read(p,'action-title')=='Study solved'
            p.locator('#reset').click()
            point(p,'e3').click()
            p.get_by_role('button',name='Withdraw · 1 stone').click()
            assert dark(p)==['b2','f2','f3','g3']
            p.locator('#stop').click()
            assert read(p,'action-title')=='Study incomplete'
            print('Keyboard path',path_focus,flush=True)
            report['desktopStudy']={'initialDark':before,'replayEditIgnored':True,'withdrawEarlyStop':read(p,'action-title')}
        else:
            p.get_by_label('Board selection').select_option('crossing')
            point(p,'e3').tap()
            positions={id:p.locator(id).bounding_box() for id in ['#board','.move-choice:first-child','.move-choice:last-child']}
            shot(p,'touch-choice')
            p.get_by_role('button',name='Withdraw · 1 stone').tap()
            for n in ('f4','f5','g5','g4'):point(p,n).tap()
            assert read(p,'action-title')=='Study solved'
            report['touchStudy']={'afterE3Boxes':positions,'result':read(p,'action-title'),'last':read(p,'logline')}
        p.get_by_label('Board selection').select_option('full')
        assert read(p,'ivory')==read(p,'basalt')=='22'
        # Deliberately use last legal options instead of the bundled first-option run.
        act='tap' if mode=='touch' else 'click'
        interactions=0
        while read(p,'turn')!='Finished':
            p.wait_for_function("document.querySelector('#turn').textContent !== 'Basalt to move'")
            if read(p,'turn')=='Finished': break
            controls=p.locator('.move-choice')
            if not controls.count():controls=p.locator('#points .target')
            if not controls.count():controls=p.locator('#points .allowed')
            getattr(controls.last,act)()
            interactions+=1
            assert interactions<=300
        outcome=read(p,'action-title')
        print(mode,outcome,interactions,flush=True)
        shot(p,mode+'-finished')
        history=[]
        while True:
            history.append((read(p,'logline'),board(p)))
            if not p.locator('#prev').is_enabled():break
            getattr(p.locator('#prev'),act)()
        history.reverse()
        # For every entry reconstruct the previous board from its written ledger.
        for i in range(1,len(history)):
            log,new=history[i]
            prev=list(history[i-1][1])
            who,move,kind,taken=log.split(' · ')
            src,tgt=move[:-1].split('–')
            index=lambda n: (5-int(n[1]))*9+ord(n[0])-ord('a')
            s,d=index(src),index(tgt)
            assert prev[s]==('I' if who=='Ivory' else 'B') and prev[d]=='.',log
            prev[s],prev[d]='.',prev[s]
            if taken.startswith('took '):
                for n in taken[5:].split(', '):
                    j=index(n)
                    assert prev[j]==('B' if who=='Ivory' else 'I'),log
                    prev[j]='.'
            assert ''.join(prev)==new,log
        assert len(history)>1
        getattr(p.locator('#live'),act)()
        assert board(p)==history[-1][1]
        report[mode+'Game']={'result':outcome,'controlActions':interactions,'verifiedLedgerSteps':len(history)-1,'finalBoard':board(p),'last':history[-1][0]}
        p.close()
    # Cancel an AI turn with a position change within the computer's initial timeout.
    p=b.new_page()
    p.goto(url); p.get_by_label('Board selection').select_option('full')
    point(p,'d3').click();point(p,'e3').click()
    if p.locator('.move-choice').count():p.locator('.move-choice').first.click()
    if p.locator('#stop').is_visible():p.locator('#stop').click()
    p.get_by_label('Board selection').select_option('fork')
    p.wait_for_timeout(650)
    assert read(p,'stepcount')=='Step 0 / 0' and dark(p)==['b2','c3','f2','f3','g3']
    report['resetDuringReply']=read(p,'stepcount')
    report['pageErrors']=errors;report['externalRequests']=remote
    assert not errors and not remote
    b.close()
(dest/'independent.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
