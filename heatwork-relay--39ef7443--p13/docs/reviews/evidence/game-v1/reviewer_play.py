import re,json,sys
from collections import deque
from pathlib import Path
from threading import Thread
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from playwright.sync_api import sync_playwright
src=Path(sys.argv[1]); out=Path(sys.argv[2])
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=src)); Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
def search(r):
 n=len(r); queue=deque([(((0,0),(1,0),(2,0)),3,0,[])])
 seen=set(); late=None; burn=None; win=None
 while queue:
  slots,f,t,hist=queue.popleft()
  if (slots,f,t) in seen: continue
  seen.add((slots,f,t))
  if all(p is None for p in slots):
   if not win:win=hist
   continue
  for pair in (0,1):
   now=list(slots);now[pair],now[pair+1]=now[pair+1],now[pair]
   nxt=tuple(None if p is None else (p[0],p[1]+3-i) for i,p in enumerate(now))
   swap='LR'[pair]
   if any(p and p[1]>r[p[0]][1] for p in nxt):
    if burn is None:burn=hist+[swap+'-']
    continue
   options=[p[0] for p in nxt if p and p[1]>=r[p[0]][0]]
   for sale in options+[None]:
    new=list(nxt); ff=f
    if sale is not None:new[next(i for i,p in enumerate(nxt) if p and p[0]==sale)]=None
    for i,p in enumerate(new):
     if p is None and ff<n:new[i]=(ff,0);ff+=1
    remaining={p[0] for p in new if p is not None} | set(range(ff,n))
    due={i for i in remaining if t+1>=r[i][2]}
    hist2=hist+[swap+('-' if sale is None else chr(65+sale))]
    if due:
     if late is None and due.intersection(options):late=hist2
     continue
    queue.append((tuple(new),ff,t+1,hist2))
 return {'best':win,'late-with-choice':late,'burn':burn,'seen':len(seen)}
def summarize(p):
 return {id:p.locator('#'+id).inner_text() for id in ['beat','paid','phase','decision','zones','queue','message']}
def do(p,m,touch=False):
 method='tap' if touch else 'click'
 getattr(p.locator('#swap'+m[0]),method)()
 preview=summarize(p)
 getattr(p.locator('[data-sale="'+m[1]+'"]'),method)()
 return {'action':m,'preview':preview,'after':summarize(p)}
results={}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(viewport={'width':1280,'height':900},locale='zh-CN')
 pageerrs=[];p.on('pageerror',lambda e:pageerrs.append(str(e)))
 p.goto(url)
 results['chromium']=b.version
 p.get_by_role('button',name='玩法说明').click();results['help']=p.locator('dialog').inner_text();p.keyboard.press('Escape')
 p.keyboard.press('1');assert '预演' in p.locator('#phase').inner_text()
 p.keyboard.press('2');assert p.locator('#swapR').get_attribute('aria-pressed')=='true'
 p.keyboard.press('Escape');assert '换位前' in p.locator('#phase').inner_text()
 p.locator('#swapL').focus();p.keyboard.press('Enter');p.keyboard.press('Tab');p.keyboard.press('Tab');results['keyboard focus']=p.evaluate('document.activeElement.outerHTML')
 p.keyboard.press('Enter');assert '01' in p.locator('#paid').inner_text()
 p.reload();assert '01' in p.locator('#paid').inner_text();p.keyboard.press('z');assert '00' in p.locator('#paid').inner_text()
 levels=[]
 for i in range(4):
  p.locator('select').select_option(index=i)
  rules=[list(map(int,re.findall(r'[0-9]+',row.inner_text()))) for row in p.locator('#orders .order').all()]
  oracle=search(rules)
  moves=oracle['best'];assert len(moves)==int(re.search(r'最短 (\d+) 拍',p.locator('#target').inner_text()).group(1))
  actions=[do(p,m) for m in moves];assert '本班齐单' in p.locator('#decision').inner_text()
  p.get_by_role('button',name='查看交单记录').click()
  code=p.locator('#code').input_value();ledger=p.locator('#ledger').inner_text()
  for _ in moves:p.locator('#back').click()
  assert '初始排架' in p.locator('#frame').inner_text()
  p.locator('#code').fill('HR1/not-a-book/L-');p.locator('#load').click();assert p.locator('#code-error').inner_text()
  p.locator('#code').fill(code);p.locator('#load').click();assert '本班齐单' in p.locator('#decision').inner_text()
  levels.append({'level':i+1,'rules-from-order-slip':rules,'oracle':oracle,'actions':actions,'replay':code,'ledger':ledger})
 results['all-levels']=levels
 m=b.new_page(viewport={'width':375,'height':667},is_mobile=True,has_touch=True,device_scale_factor=1,locale='zh-CN')
 m.on('pageerror',lambda e:pageerrs.append(str(e)))
 m.goto(url)
 def boxes():
  return {'viewport':[m.evaluate('innerWidth'),m.evaluate('innerHeight')],'scrollWidth':m.evaluate('document.documentElement.scrollWidth'),'elements':{id:m.locator('#'+id).bounding_box() for id in ['decision','orders','swapL','swapR','undo','help']}}
 results['mobile-initial']=boxes()
 for cls in ['burn','late-with-choice']:
  if m.locator('#reset').is_enabled():
   m.locator('#reset').tap();m.locator('#do-reset').tap()
  path=levels[0]['oracle'][cls]
  events=[do(m,x,True) for x in path[:-1]]
  last=path[-1]; m.locator('#swap'+last[0]).tap()
  m.locator('#decision').scroll_into_view_if_needed()
  pre=summarize(m); metrics=boxes()
  if cls=='late-with-choice':m.screenshot(path=out/'mobile-deadline-preview.png')
  m.locator('[data-sale="'+last[1]+'"]').tap()
  lost=summarize(m);assert '本班失约' in lost['decision']
  if cls=='late-with-choice':m.screenshot(path=out/'mobile-deadline-loss.png')
  m.locator('#retry').tap()
  results['mobile-'+cls]={'path':path,'prior':events,'preview':pre,'preview-layout':metrics,'settled':lost,'undone':summarize(m)}
 results['page-errors']=pageerrs; assert not pageerrs
 with (out/'chromium-actions.json').open('w') as f:json.dump(results,f,ensure_ascii=False,indent=2)
 for e in levels:print(e['level'],e['oracle'])
 print('touch issue',results['mobile-late-with-choice']['preview'],results['mobile-late-with-choice']['preview-layout'],results['mobile-late-with-choice']['settled']['decision'])
 b.close()
