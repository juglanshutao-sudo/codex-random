from playwright.sync_api import sync_playwright
from pathlib import Path
from contextlib import redirect_stderr
from fractions import Fraction as F
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from collections import deque
import json,threading,itertools
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
srv=ThreadingHTTPServer(('127.0.0.1',0),Quiet);threading.Thread(target=srv.serve_forever,daemon=True).start()
def link(pre):return f'http://127.0.0.1:{srv.server_port}/'+next(Path().glob(pre+'*--p*')).name+'/'
def route(level):
 q=deque([(level['start'],(0,1),(0,0),[])])
 while q:
  pos,load,prog,path=q.popleft()
  if all(v is None for v in load):return path
  for i,d in enumerate(level['deck']):
   if i in path:continue
   a,b=d['move'];p,q2=pos;cargo=list(load);g=list(prog)
   for j in range(1,a+b+1):
    if (p+a*F(j,a+b) -q2+b*F(j,a+b))%12==0:cargo.reverse()
   x=[(p+a)%12,(q2-b)%12]
   for c,obj in enumerate(cargo):
    if obj is not None and x[c]==level['routes'][obj][g[obj]]:
     g[obj]+=1
     if g[obj]==len(level['routes'][obj]):cargo[c]=None
   q.append((x,cargo,g,path+[i]))
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 ctx=browser.new_context(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce')
 tab=ctx.new_page();errs=[];tab.on('pageerror',lambda x:errs.append(str(x))); tab.goto(link('bedding'));l=tab.locator
 def click(s):l(s).tap()
 def survey(s):
  click('#change');l('#seed-input').fill(s);click('#seed-form .commit')
 def move(m,cell):click(f'[data-tool="{m}"]');l('#cells button').nth(cell).tap();click('#act')
 def val(s):return l(s).inner_text()
 survey('!');print('09 invalid seed dialog',l('#new-slab').is_visible(),l('#seed-input').evaluate('e=>e.validity.patternMismatch'));click('#new-slab .close')
 survey('CORE-24')
 move('probe',14);print('09 probe C3',val('#last'),val('#budget'));move('vertical',2);print('09 cut C1',val('#last'),val('#budget'),val('#selection'),l('#act').is_disabled(),val('#forecast'))
 tab.reload();print('09 after reload',val('#seed-tag'),val('#last'),val('#budget'),val('#selection'),l('#act').is_disabled(),val('#forecast'))
 move('horizontal',12);print('09 independent victory',val('#summary'));tab.reload();print('09 terminal',val('#summary'));click('#retry');print('09 retry',val('#budget'),val('#seed-tag'))
 survey('MARL-01');move('probe',7);move('vertical',7);print('09 bad cut',val('#last'),val('#specimens'))
 if not l('#end').is_visible():move('horizontal',21)
 print('09 bad summary',val('#summary'));tab.reload();print('09 reload bad',val('#summary'))
 tab.evaluate("localStorage.setItem('fieldwork.bedding-plane.v1',JSON.stringify({v:1,seed:'CORE-24',moves:[{mode:'probe',cell:1000}]}))");tab.reload();print('09 corrupt',val('#seed-tag'),val('#saved'),val('#budget'))
 tab.goto(link('crossing'));levels=tab.evaluate('Routes');print('10 disabled empty',l('#run').is_disabled())
 def card(i):l('#deck button').nth(i).tap()
 def run():
  click('#run');tab.wait_for_function("['Both items delivered','Route unfinished'].includes(document.querySelector('#status').textContent)")
 card(0);card(1);run();print('10 AB',val('#status'),val('#log'));click('#undo');click('#undo');click('#undo')
 for i,lev in enumerate(levels):
  sol=route(lev); print('10 shortest',i+1,sol)
  for j in sol:card(j)
  tab.reload();print('10 restored',val('#queue'));run();print('10 outcome',val('#status'),val('#log'))
  if i==1:
   click('#undo');click('#undo');tab.reload();draft=val('#queue');click('#choose');click('#best');tab.wait_for_function("document.querySelector('#status').textContent==='Both items delivered'");print('10 best replay',val('#log'));click('#undo');assert val('#queue')==draft
   click('#choose');l('[data-route="2"]').tap()
  elif i<4:click('#run')
 tab.evaluate("localStorage.setItem('circular-post/v1','{bad')");tab.reload();print('10 malformed',val('#status'),val('#storemsg'),val('#queue'))
 print('errors',errs);browser.close()
srv.shutdown()
