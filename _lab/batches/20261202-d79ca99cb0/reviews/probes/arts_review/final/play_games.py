from pathlib import Path
import argparse,itertools,os,re,threading
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
from fractions import Fraction as F
parser=argparse.ArgumentParser(description="Replay P09 and P10 as a player through local HTTP.")
parser.add_argument("repository",type=Path)
parser.add_argument("output",type=Path)
args=parser.parse_args()
root=args.repository.resolve()
out=args.output.resolve()
out.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(root))); threading.Thread(target=srv.serve_forever,daemon=True).start()
def link(pre):return f'http://127.0.0.1:{srv.server_port}/'+next(root.glob(pre+'*--p*')).name+'/'
def groups_possible(labels):
 def connected(t):
  return sum(abs(i%6-j%6)+abs(i//6-j//6)==1 for i,j in itertools.combinations(t,2))==2
 tris=[set(t) for t in itertools.combinations(range(36),3) if connected(t)]
 def side(g,dim,e):return {(i%6 if dim==0 else i//6)<e for i in g}
 def sep(gs):
  if len(gs)<2:return True
  for dim,e in itertools.product(range(2),range(1,6)):
   sides=[side(g,dim,e) for g in gs]
   if all(len(x)==1 for x in sides) and set.union(*sides)=={True,False} and all(sep([g for g,x in zip(gs,sides) if b in x]) for b in (True,False)):return True
  return False
 options=[]
 for name in ('Trilobite','Ammonite','Fern frond'):
  known={i for i,t in enumerate(labels) if t==name}
  options.append([tri for tri in tris if known <= tri and all(labels[i] in (name,'unmapped') for i in tri)])
 return [gs for gs in itertools.product(*options) if len(set.union(*gs))==9 and sep(gs)]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
 tab=b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce');l=tab.locator
 failures=[];tab.on('pageerror',lambda e:failures.append(str(e)))
 def click(s):l(s).tap()
 def val(s):return l(s).inner_text()
 def survey(s):
  click('#change');l('#seed-input').fill(s);click('#seed-form .commit')
 def tool(m,cell):click(f'[data-tool="{m}"]');l('#cells button').nth(cell).tap()
 tab.goto(link('bed'));survey('CORE-24');tool('probe',14);click('#act');tool('vertical',2);click('#act')
 tab.reload();print('09 restored',val('#budget'),val('#selection'),val('#forecast'),l('#act').is_enabled());assert l('#act').is_enabled()
 tool('horizontal',12);click('#act');assert '3 intact' in val('#summary')
 survey('PEAT-SKY-607')
 for action in [None,('probe',19),('probe',9)]:
  if action:
   tool(*action);click('#act')
  labels=[x.split(', ',1)[1] for x in l('#cells button').evaluate_all('e=>e.map(x=>x.getAttribute("aria-label"))')]
  gs=groups_possible(labels)
  for m,cell in [('vertical',3),('horizontal',12)]:
   tool(m,cell)
   if not l('#cut-study').evaluate('e=>e.open'):click('#cut-study summary')
   tab.wait_for_function("document.querySelector('#study-intro').textContent.length > 0")
   edge=(cell%6 if m=='vertical' else cell//6)+1
   def actual(g):
    sides=[set((i%6 if m=='vertical' else i//6)<edge for i in t) for t in g]
    broken=sum(len(x)==2 for x in sides);lift=sum(sides.count({z})==1 for z in [True,False]);return broken,-lift
   res=sorted(set(actual(g) for g in gs));total=int(re.search('[0-9,]+',val('#study-intro'))[0].replace(',',''))
   print('09 blind oracle',action,m,cell,len(gs),res,val('#study-head'),val('#witnesses').replace('\n','/'))
   assert total==len(gs); expected=[f'{u} fractured · {-v} lifted' for u,v in ([res[0],res[-1]] if len(res)>1 else res)]
   assert l('#witnesses figcaption').all_text_contents()==expected
 tab.screenshot(path=out/'independent-study.png',full_page=True)
 print('09 budget',val('#budget'));click('#act');print('09 cut outcome',val('#last'))
 tab.goto(link('cross'));click('#choose');click('[data-route="3"]')
 def queue(ids):
  for j in ids:l('#deck button').nth(j).tap()
 queue([1,4]);click('#run');tab.wait_for_function("document.querySelector('#status').textContent==='Route unfinished'")
 print('10 confirmed record',val('#log'));assert '3/16' in val('#log') and '15/16' in val('#log')
 click('#inspect');beat=[]
 while True:
  beat.append((val('#beat-index'),val('#beat-title'),val('#blue-load'),val('#red-load')))
  if l('#nextbeat').is_disabled():break
  click('#nextbeat')
 print('10 BE',beat)
 tab.keyboard.press('ArrowLeft');assert '15/16' in val('#beat-index');tab.keyboard.press('ArrowLeft');assert '3/16' in val('#beat-index')
 click('#close');click('#choose');click('[data-route="4"]')
 queue([3,4,6]);click('#inspect');original=val('#trial');click('#nextbeat')
 while 'Arrive' not in val('#beat-title'):click('#nextbeat')
 l('#options button[aria-label^="Try card F,"]').tap()
 trial=val('#trial');print('10 new branch',original,trial,val('#beat-index'),val('#beat-title'))
 assert trial.split('  ›  ')==['D','F'] or trial.replace(' ','')=='D›F'
 click('#restore');assert val('#trial')==original;click('#nextbeat')
 while 'Arrive' not in val('#beat-title'):click('#nextbeat')
 l('#options button[aria-label^="Try card F,"]').tap();tab.screenshot(path=out/'independent-branch.png',full_page=True);click('#adopt');tab.reload();assert val('#queue').replace('\n','')=='D›F'
 click('#run');tab.wait_for_function("document.querySelector('#status').textContent==='Route unfinished'");print('10 D F final',val('#log'))
 print('web errors',failures);assert failures==[];b.close()
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
 t=b.new_page(viewport={'width':1280,'height':800});t.goto(link('cross'));l=t.locator
 l('#choose').click();l('[data-route="2"]').click()
 for i in [2,4]:l('#deck button').nth(i).click()
 l('#run').click();t.wait_for_function("document.querySelector('#status').textContent==='Route unfinished'")
 print(l('#log').inner_text());record=l('#log').inner_text();assert 0<=record.find('Exchange at stop 00')<record.find('Letter stamped at 00')
 t.goto(link('bed'));l('#act').click();t.reload();print('09 default after single probe',l('#forecast').inner_text(),l('#act').is_disabled())
 b.close()
srv.shutdown()
