"""Independent release-candidate probe; run from this project's directory."""
import json, os, shutil, sys, tempfile, threading
from contextlib import contextmanager
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

@contextmanager
def session():
    with tempfile.TemporaryDirectory() as work, sync_playwright() as pw:
        server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=Path.cwd()))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        url = f'http://127.0.0.1:{server.server_port}/index.html'
        p = browser.new_page(accept_downloads=True)
        p.goto(url)
        p.set_default_timeout(6000)
        try:
            yield p, Path(work), url, browser
        finally:
            browser.close()
            server.shutdown()

def save(p, button, destination):
    with p.expect_download() as download:
        p.click(button)
    download.value.save_as(destination)

def upload(p, selector, data):
    p.locator(selector).set_input_files({'name':'material.json','mimeType':'application/json','buffer':json.dumps(data).encode()})
from collections import deque
from functools import lru_cache
import re
def solve(p):
 ports=[]
 for i in range(3):
  lab=p.inner_text('[data-port="'+str(i)+'"]').strip()[-2:];ports.append(ord(lab[0])-65+(int(lab[1])-1)*6)
 candidates=tuple(map(int,p.locator('.cell.candidate').evaluate_all('xs=>xs.map(x=>x.dataset.tile)')))
 rows={}
 for tide in range(3):
  p.click(f'[data-tide="{tide}"]');water=set(map(int,p.locator('.cell[aria-label*="水域"]').evaluate_all('xs=>xs.map(x=>x.dataset.tile)')))
  for di,dock in enumerate(ports):
   seen={dock:0};q=deque([dock])
   while q:
    a=q.popleft();x,y=a%6,a//6
    for j in [a-1 if x>0 else -1,a+1 if x<5 else -1,a-6 if y>0 else -1,a+6 if y<5 else -1]:
     if j>=0 and j not in water and j not in seen:seen[j]=seen[a]+1;q.append(j)
   rows[3*di+tide]={c:((seen[c]+1)//2 if c in seen else -1) for c in candidates}
 @lru_cache(None)
 def policy(left):
  if len(left)==1:return (0,None)
  best=(100,None)
  for q,r in rows.items():
   groups={}
   for c in left:groups.setdefault(r[c],[]).append(c)
   if len(groups)<2:continue
   depth=1+max(policy(tuple(l))[0] for l in groups.values())
   if depth<best[0]:best=(depth,q)
  return best
 return candidates,rows,policy
if '--baseline' in sys.argv:
    with session() as (p,d,_,__):
        p.set_viewport_size({'width':360,'height':740})
        y=p.locator('#ask').bounding_box()['y']
        print('baseline survey y',y,'viewport',740,'quick controls',p.locator('#quickAsk').count())
        assert y>=740 and not p.locator('#quickAsk').count()
    raise SystemExit

with session() as (p,d,_,__):
    for lev,seed in [(0,24),(1,0),(2,999999)]:
        p.click('#cases');p.select_option('#chooselevel',str(lev));p.fill('#seed',str(seed));p.click('#start')
        candidates,rows,policy=solve(p);left=candidates;spent=0;budget=[2,3,3][lev]
        while len(left)>1:
            p.click('#strategy');nums=list(map(int,p.locator('.strategyNumbers strong').all_text_contents()))
            assert nums==[len(left),budget-spent,policy(left)[0]]
            p.click('#showRecommendation');q=int(p.get_attribute('#previewBest','data-suggestion'))
            groups={}
            for c in left: groups.setdefault(rows[q][c],[]).append(c)
            assert 1+max(policy(tuple(g))[0] for g in groups.values())==policy(left)[0]
            expected=sorted((v,len(g),policy(tuple(g))[0]) for v,g in groups.items())
            actual=[]
            for tr in p.locator('.branchTable tbody tr').all():
                a,n,w=tr.locator('td').all_text_contents()
                val=-1 if a=='不通' else (int(a.split('–')[0])+1)//2
                actual.append((val,int(n.split()[0]),int(w.split()[0])))
            assert sorted(actual)==expected
            p.click('#previewBest');assert p.locator('#log details').count()==spent
            p.click('#ask');spent+=1
            ans=p.locator('#log summary strong').last.text_content()
            val=-1 if ans=='不通' else (int(ans.split('–')[0])+1)//2
            left=tuple(groups[val]);print('level',lev,'public',nums,'recommendation',q,'candidate groups',expected,'answer',ans)
        p.click(f'[data-tile="{left[0]}"]');p.click('#dig');p.click('#confirmDig')
        assert p.inner_text('#debrief h3')=='定位成功'
        p.click('#analyzeRun');p.select_option('#strategyPrefix','0')
        assert list(map(int,p.locator('.strategyNumbers strong').all_text_contents()))==[len(candidates),budget,policy(candidates)[0]]
        p.keyboard.press('Escape')

    p.click('#cases');p.select_option('#chooselevel','0');p.fill('#seed','24');p.click('#start')
    cs,rows,policy=solve(p)
    # The public walkthrough and the first solved case identified F3, index 17.
    # Deliberately consume a bad observation with a hard remaining branch.
    q=next(i for i in rows if policy(tuple(c for c in cs if rows[i][c]==rows[i][17]))[0]>1)
    p.click(f'[data-port="{q//3}"]');p.click(f'[data-tide="{q%3}"]');p.click('#ask');p.click('#strategy')
    numbers=list(map(int,p.locator('.strategyNumbers strong').all_text_contents()))
    print('over-budget',q,numbers,p.inner_text('#strategyStatus'))
    assert numbers[2]>numbers[1] and '无法保证' in p.inner_text('#strategyStatus')
