import os
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import base64,io,json,re,sys,time
from playwright.sync_api import sync_playwright
from PIL import Image
from scipy.ndimage import label
import numpy as np
ROOT=Path.cwd()
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
def review09(b,url):
 p=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
 p.goto(url);p.set_default_timeout(4000)
 def atlas(n): p.tap('#atlas');p.tap('[data-level="%s"]'%n)
 def choose(w,d): p.tap('#well-'+str(w));p.tap('#dir-'+str(d))
 def snapshot(): return [p.locator(s).inner_text() for s in ['#wells [aria-pressed=true]','#directions [aria-pressed=true]','#buds','#shots','#message','#previous']]
 def apply(): p.tap('#hint'); p.tap('#applyTip')
 atlas(2);choose(1,4);p.tap('#fire')
 before=snapshot();p.reload();assert snapshot()==before
 atlas(4);atlas(2);assert snapshot()==before
 choose(0,0);draft=snapshot();assert 'B 井' in draft[-1];p.reload();assert snapshot()==draft
 p.tap('#replay');p.wait_for_function("!document.querySelector('#fire').disabled");assert snapshot()==draft
 p.tap('#fire');assert '已复苏' in snapshot()[4]
 p.tap('#restart');choose(0,0);p.tap('#fire');p.tap('#hint');first=p.locator('#dialogBody').inner_text();assert '撤销 1' in first
 p.tap('#closeDialog');choose(1,4);p.tap('#fire');p.tap('#hint');second=p.locator('#dialogBody').inner_text();assert '撤销 2' in second;p.tap('#rewindTip');assert snapshot()[3]=='2 / 2'
 p.reload();assert snapshot()[3]=='2 / 2'
 # New variant: solve the five-stage finale using just free hints, checking every preview survives reload before acting.
 atlas(4);traces=[]
 for n in range(4):
  shots=p.locator('#shots').inner_text()
  apply();tip=snapshot();assert tip[3]==shots
  p.reload();assert snapshot()==tip
  p.tap('#fire');traces.append([tip[:2],snapshot()[2:4]])
 assert '已复苏' in snapshot()[4] and p.locator('#hint').is_disabled()
 p.set_viewport_size({'width':320,'height':680});assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.close()
 return dict(before=before,draft=draft,rewind=[first,second],finale=traces)
def ref(moves):
 walls={3,10,17,21,23,24,25,27,31,38,45}
 side={8:1,40:2};side.update({k:1+(i%2) for i,k in enumerate(moves)})
 opens=set(range(49))-walls-set(side);allopen=set(opens);votes={}
 while_mode=[(1,0),(0,1),(-1,0),(0,-1)]
 for i in opens:
  v=[0,0,0]
  for dx,dy in while_mode:
   x,y=i%7,i//7
   while True:
    x+=dx;y+=dy;j=x+y*7
    if x<0 or x>=7 or y<0 or y>=7 or j in walls:break
    if j in side:v[side[j]]+=1;break
  votes[i]=v
 score=[0,0,0];groups=[]
 while opens:
  k=min(opens);opens.remove(k);cells=[k]
  for a in cells:
   for dx,dy in while_mode:
    x=a%7+dx;y=a//7+dy;j=x+y*7
    if 0<=x<7 and 0<=y<7 and j in opens:opens.remove(j);cells.append(j)
  v1=sum(votes[a][1] for a in cells);v2=sum(votes[a][2] for a in cells)
  winner=0 if v1==v2 else 1 if v1>v2 else 2
  score[winner]+=len(cells);groups.append([cells,v1,v2,winner])
 return score[1:],groups,allopen
def review14(b,url):
 p=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
 p.goto(url);p.set_default_timeout(5000)
 def click(s): p.locator(s).click()
 def scores():return [int(p.locator('#'+s+'-score').inner_text()) for s in ['red','blue']]
 def cell(i):click('[data-cell="%s"]'%i)
 def move(i):cell(i);click('#place')
 def init():click('#new');p.locator('[value=local]').check();click('#start')
 init();click('#audit summary');baseline=scores();assert baseline==[18,18]
 cell(26);assert scores()==ref([26])[0]==[27,8]
 rows=p.locator('.zone').all_inner_texts();owners=p.locator('.cell').evaluate_all('els=>els.map(e=>e.dataset.owner)'); changed=p.locator('.changed').count();assert len(rows)==3 and changed==9 and owners[4]=='1'
 click('[data-zone="1"]');click('#sources details summary');sources=p.locator('#sources').inner_text();assert 'F4' in sources and all(x in sources for x in ['F1','F2','F3'])
 click('#lines');assert p.locator('#beams line').count()==0 and '关' in p.locator('#lines').inner_text();click('#lines')
 click('#reply summary');p.wait_for_function("document.querySelector('#variation').textContent.length>5");opp=p.locator('#variation').inner_text();assert '另选' in opp
 click('#cancel');assert scores()==baseline and p.locator('.changed').count()==0
 cell(26);click('#place');assert scores()==[27,8] and p.locator('.zone').all_inner_texts()==rows and owners==p.locator('.cell').evaluate_all('els=>els.map(e=>e.dataset.owner)')
 move(1);click('#prev');assert scores()==[27,8] and p.locator('#place').is_hidden();click('#live');assert scores()==ref([26,1])[0]
 # New penultimate position. Evaluate all possible final responses using independent scan + region flood and compare actual end.
 init();sequence=[0,46,28,5,16,47,35,4,12,19]
 for i in sequence:move(i);assert scores()==ref(sequence[:sequence.index(i)+1])[0]
 target=42;cell(target);click('#reply summary');p.wait_for_function("document.querySelector('#variation').textContent.includes('最佳终局')")
 reply=int(p.locator('#variation').get_attribute('data-move'));prediction=p.locator('#variation').inner_text()
 s,groups,opens=ref(sequence+[target]); assert s==scores()
 outcome={j:ref(sequence+[target,j])[0] for j in opens}; diff=lambda a:a[1]-a[0];assert diff(outcome[reply])==max(map(diff,outcome.values()))
 click('#place');cell(reply);assert p.locator('#reply').is_hidden();click('#place');assert scores()==outcome[reply]
 final=scores();p.reload();assert scores()==final
 p.set_viewport_size({'width':320,'height':680});assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.close();return dict(preview=[27,8],baseline=baseline,regions=rows,changed=changed,sources=sources,openingReply=opp,newPosition=sequence,eleventh=target,lastReply=reply,replyOptions=len(opens),prediction=prediction,final=final)
def review10(b,url):
 def fresh():
  p=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,accept_downloads=True)
  p.set_default_timeout(4500);p.goto(url);return p
 def make(axis):
  mask=[''.join('1' if 106<=x<=122 and 70<=y<=90 else '0' for x in range(216)) for y in range(144)]
  return {'format':'bridgecut/1','w':216,'h':144,'cellMM':.5,'id':'custom','name':'Probe'+axis,'latin':'Calibration','rows':mask,'bridges':[],'width':1}
 def inp(p,doc):
  p.locator('#designfile').set_input_files({'name':'calibration.json','mimeType':'application/json','buffer':json.dumps(doc).encode()});p.wait_for_function("document.querySelector('#name').textContent.startsWith('Probe')")
 def download(p,selector):
  with p.expect_download(timeout=4000) as event:p.locator(selector).click()
  return Path(event.value.path()).read_bytes()
 def save_state(p):return json.loads(download(p,'#save'))
 def touch(p,x,y):
  p.locator('.sheet').scroll_into_view_if_needed();art=p.locator('#art').bounding_box()
  p.touchscreen.tap(art['x']+(x+.5)*art['width']/216,art['y']+(y+.5)*art['height']/144)
 def sample(p,data):
  raw=p.evaluate("""async (svg)=>{const a=new Image();a.src='data:image/svg+xml,'+encodeURIComponent(svg);await a.decode();const c=document.createElement('canvas');c.width=216;c.height=144;let x=c.getContext('2d');x.fillStyle='white';x.fillRect(0,0,216,144);x.drawImage(a,0,0,216,144);return c.toDataURL().split(',')[1];}""",data.decode())
  return np.asarray(Image.open(io.BytesIO(base64.b64decode(raw))))[:,:,0]>127
 result={}; figs={}
 for axis,pts in [('h',[(102,80),(128,80)]),('v',[(115,66),(115,97)])]:
  p=fresh();doc=make(axis);inp(p,doc);p.tap('#zoom');p.tap('#panRight');p.tap('#panDown')
  ruler=p.locator('.measure').inner_text();p.tap('[data-tool=bridge]')
  for point in pts:touch(p,*point)
  assert p.locator('#bridgeCount').inner_text()=='1'
  doc=save_state(p)
  endpoints=[(doc['bridges'][0][k]['x'],doc['bridges'][0][k]['y']) for k in ('a','b')];assert endpoints==pts
  p.tap('#zoom');assert p.locator('#panbar').is_hidden();p.close();measure=[]
  for width in [1,1.5,2,2.5,3,3.5,4,4.5,5,5.5,6]:
   p=fresh();inp(p,doc);p.locator('#bridges button').first.click();p.locator('#width').fill(str(width));p.locator('#width').blur()
   data=download(p,'#export');assert b'width="108mm"' in data and b'height="72mm"' in data
   paper=sample(p,data)
   w=float((paper[70:91,115] if axis=='h' else paper[80,106:123]).sum()*.5)
   assert w==width and label(paper)[1]==1
   assert np.all(paper[:5,:]) and np.all(paper[-5:,:]) and np.all(paper[:,:5]) and np.all(paper[:,-5:])
   measure.append(w);p.close()
  result[axis]=dict(zoomTouch=pts,ruler=ruler,widths=measure)
 p=fresh();ring=p.locator('#target').bounding_box();before=p.locator('#count').inner_text()
 p.tap('#zoom');p.tap('#apply');after=p.locator('#count').inner_text();assert before=='42' and after=='41'
 p.tap('#all');assert p.locator('#count').inner_text()=='00';p.tap('#print');data=download(p,'#export');paper=sample(p,data);assert label(paper)[1]==1
 p.set_viewport_size({'width':320,'height':680});assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.close();result['moth']=dict(ringPixels=ring['width'],suggestion=[before,after],connectedComponents=int(label(paper)[1]));return result
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT)) as server,sync_playwright() as pw:
 Thread(target=server.serve_forever,daemon=True).start();b=pw.chromium.launch(executable_path=os.environ.get('REVIEW_CHROMIUM'),args=['--no-sandbox','--disable-dev-shm-usage'])
 jobs={'P09':('fault',review09),'P10':('bridge',review10),'P14':('shadow',review14)}
 for key in sys.argv[1:]:
  prefix,fn=jobs[key];url=f'http://127.0.0.1:{server.server_port}/'+next(ROOT.glob(prefix+'*')).name+'/'
  out=fn(b,url);out['browser']=b.version;(ROOT/(key+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2));print(key,out,flush=True)
 b.close()
