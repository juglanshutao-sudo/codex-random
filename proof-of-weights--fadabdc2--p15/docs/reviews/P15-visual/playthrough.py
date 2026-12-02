"""Public-controls-only play using independently derived rankings and greedy evidence acquisition."""
from collections import Counter
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from itertools import combinations, permutations, product
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
import json, re, sys
D=Path(__file__).parent
wards=('Quay','Bank','Rise')
works=[('Ferry','Lamps','Crane'),('Pump','Sluice','Cistern'),('Kitchen','Clinic','School')]
pairs=list(combinations(range(3),2));assignments=list(permutations(range(3)))
def score(w,a):
    ranks=[r.index(x) for r,x in zip(w,a)]
    return max(ranks)<2 and ranks.count(0)>=2
possible=[w for w in product(assignments,repeat=3) if any(score(w,a) for a in assignments)]
def vote(w,q):
    i,j=pairs[q%3]
    return sum(w[k].index(i)<w[k].index(j) for k in pairs[q//3])
def parse(p,names):
    data=[]
    for row in p.locator('.log li:has(b)').all():
        ab,xy=row.locator('b').inner_text().split(' · ')
        a=pairs.index(tuple(wards.index(s) for s in ab.split(' & ')))
        b=pairs.index(tuple(names.index(s) for s in xy.split(' / ')))
        data.append((3*a+b,int(row.locator('small').inner_text()[0])))
    return data
class Files(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
record={}
with ThreadingHTTPServer(('127.0.0.1',0),partial(Files,directory=sys.argv[1])) as server,sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    base='http://127.0.0.1:'+str(server.server_port)+'/'
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for device,seed,width,height in [('desktop',4294967295,1280,800),('touch',0,320,568)]:
        touch=device=='touch'
        ctx=browser.new_context(viewport={'width':width,'height':height},is_mobile=touch,has_touch=touch,accept_downloads=True,reduced_motion='reduce')
        p=ctx.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(base+'?folio='+str(seed));run=[]
        def press(selector):
            obj=p.locator(selector)
            if touch:obj.tap()
            else:obj.click()
        press('#show-rules');assert 'first choices' in p.locator('dialog').inner_text()
        press('#close-rules')
        for act,names in enumerate(works):
            press('#nav-evidence');clues=parse(p,names)
            if act==0:opening=clues[:]
            press('#nav-hearing')
            n=0
            while True:
                pool=[w for w in possible if all(vote(w,q)==v for q,v in clues)]
                target=max(assignments,key=lambda a:sum(score(w,a) for w in pool))
                guaranteed=sum(score(w,target) for w in pool)
                if guaranteed==len(pool) or '0 ' in p.locator('.budget').inner_text():break
                unused=set(range(9))-{q for q,_ in clues}
                # Seek the smallest expected survivor group; reverse-index tie breaks.
                def loss(q):
                    c=Counter(vote(w,q) for w in pool)
                    return (sum(n*n for n in c.values()),-q)
                q=min(unused,key=loss)
                press(f'#pick-0-{q//3}');press(f'#pick-1-{q%3}');press('#ask')
                left=int(p.locator('.tallies b').first.inner_text())
                clues.append((q,left));n+=1
                if n==1:
                    p.reload()
                    assert int(p.locator('.tallies b').first.inner_text())==left
            press('#nav-evidence')
            assert parse(p,names)==clues
            assert p.locator('.paper .index').first.inner_text().lower()==f'{len(pool)} of 156 profiles'
            press('#nav-draft')
            for i,a in enumerate(target):p.locator(f'#ward-{i}').select_option(str(a))
            assert tuple(int(x.input_value()) for x in p.locator('.assignment select').all())==target
            press('#file');press('#revise');press('#file');press('#confirm-file')
            proof=p.locator('.proof').inner_text()
            assert f'{guaranteed} of {len(pool)}' in proof
            if guaranteed==len(pool):assert p.locator('.verdict h2').inner_text()=='Strong charter'
            ranks=[x.inner_text() for x in p.locator('.ballot li.awarded').all()]
            assert len(ranks)==3 and all(names[t] in s for s,t in zip(ranks,target))
            if act==2:p.screenshot(path=str(D/(device+'-last-filing.png')),full_page=True)
            run.append({'act':act+1,'paid':n,'pool':len(pool),'support':guaranteed,'allocation':target,'verdict':p.locator('.verdict h2').inner_text(),'minutes':clues})
            press('#next')
        ending=p.locator('.archive h1').inner_text()
        assert p.locator('.archive-list details').count()==3
        press('.archive-list details:last-child summary')
        p.reload();assert p.locator('.archive h1').inner_text()==ending
        with p.expect_download() as d:press('#download')
        d.value.save_as(str(D/(device+'-minutes.json')))
        export=json.loads((D/(device+'-minutes.json')).read_text())
        assert export['folio']==seed and len(export['hearings'])==3
        for h,r in zip(export['hearings'],run):
            assert h['spent']==r['paid'] and h['strong']==r['support'] and h['charter']==list(r['allocation'])
        press('#replay');press('#nav-evidence')
        assert parse(p,works[0])==opening
        # Exhaust opening allowance and refuse duplicates; complete an intentional immediate-filing path afterward.
        press('#nav-hearing')
        for q in range(9):
            press(f'#pick-0-{q//3}');press(f'#pick-1-{q%3}')
            if p.locator('#ask').is_enabled():
                press('#ask')
                press(f'#pick-0-{q//3}');press(f'#pick-1-{q%3}')
                assert not p.locator('#ask').is_enabled()
        assert p.locator('.budget').inner_text().lower()=='0 motions left'
        assert 'The floor is closed.' in p.locator('.working').inner_text()
        for i in range(3):
            press('#nav-draft');press('#file');press('#confirm-file');press('#next')
        press('#new');fresh=p.locator('#seed').inner_text()
        assert fresh.startswith('Folio ') and not fresh.startswith(f'Folio {seed} ·')
        assert p.locator('.budget').inner_text().lower()=='6 motions left'
        assert not errors,errors
        record[device]={'seed':seed,'viewport':[width,height],'hearings':run,'ending':ending,'archiveReopened':True,'sameSeedReplay':True,'depletedBudgetAndDuplicate':True,'freshDeal':fresh,'pageErrors':errors}
        print(device,ending,[r['paid'] for r in run],flush=True);ctx.close()
    browser.close()
(D/'independent.json').write_text(json.dumps(record,indent=2)+'\n')
