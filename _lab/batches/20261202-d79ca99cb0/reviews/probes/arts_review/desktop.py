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
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 tab=b.new_page(viewport={'width':1280,'height':820})
 l=tab.locator;tab.goto(link('bedding'))
 l('#cells button').nth(15).focus()
 for k in ['ArrowLeft','ArrowDown','1','Enter','ArrowUp','3','Enter','ArrowUp','2','Enter']:tab.keyboard.press(k)
 print('09 desktop',l('#summary').inner_text(),l('#last').inner_text())
 tab.goto(link('crossing'));l('#choose').click();l('[data-route="3"]').click()
 for i in (1,4):l('#deck button').nth(i).click()
 l('#run').click();tab.wait_for_timeout(250);l('#run').click();frozen=l('#hands').inner_html();tab.wait_for_timeout(300)
 print('10 paused',l('#status').inner_text(),frozen==l('#hands').inner_html())
 l('#run').click();tab.wait_for_function("document.querySelector('#status').textContent==='Route unfinished'")
 print('10 BE',l('#log').inner_text());l('#action2').click();tab.wait_for_timeout(80);l('#action2').click();print('10 stop',l('#status').inner_text(),l('#queue').inner_text())
 b.close()
srv.shutdown()
