from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright,expect
import argparse, json, shutil, wave, io, math, array
parser=argparse.ArgumentParser()
parser.add_argument('project',type=Path)
parser.add_argument('output',type=Path)
args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=args.project))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
 p=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=1)
 results={'reviewer':'/root/review_ui','commit':'04cef619e336320e0049dfc049eb9871c70c0011','chromium':browser.version,'viewport':[390,844]}
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 def go():p.goto(f'http://127.0.0.1:{server.server_port}/')
 def image(name):p.screenshot(path=args.output/('ui-final-'+name+'.png'),full_page=True)
 go();p.locator('.sq .K').wait_for()
 def setup(id):
  p.locator('#setupbtn').tap();p.select_option('#start',id);p.select_option('#opponent','duo');p.locator('#config .primary').tap()
 def cell(s):return p.locator(f'[data-cell="{s}"]')
 def move(a,b):cell(a).tap();cell(b).tap()
 def agree():p.locator('#drawbtn').tap();p.locator('#confirmAction').tap()
 def entries():return p.locator('#log .entry').all_inner_texts()
 def xy(s):return [ord(s[0])-65,int(s[1:])-1]
 def route():
  a=p.locator('.sq.passage').evaluate_all('(cs)=>cs.map(c=>[c.dataset.cell,c.dataset.piece,c.title])')
  import re
  a.sort(key=lambda t:int(re.search(r'示例通道第 (\d+) 格',t[2]).group(1)))
  assert all(t[1]!='A' for t in a)
  coords=[xy(t[0]) for t in a];assert a[0][1] in ('D','K') and any(k in (0,10) for k in coords[-1]) and all(abs(x-a0)+abs(y-b0)==1 for (x,y),(a0,b0) in zip(coords,coords[1:]))
  return [t[0] for t in a]
 setup('ring');move('F10','F9');results['openF9']=route();image('open-gap')
 setup('ring');move('F10','H10');results['openH10']=route();assert results['openH10']!=results['openF9']
 setup('ring');move('F10','F8');assert p.locator('.sq.ring').count()==8 and p.locator('.sq.passage').count()==0;expect(p.locator('#status')).to_have_text('攻方胜利')
 blocked=set(p.locator('.sq.ring').evaluate_all('(cs)=>cs.map(c=>c.dataset.cell)'))
 frontier={tuple(xy(k)) for k in ['E6','F6','G6']};visited=set(frontier)
 while frontier:
  more=set()
  for x,y in frontier:
   assert x not in (0,10) and y not in (0,10)
   for u,v in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
    if (u,v) not in visited and chr(65+u)+str(v+1) not in blocked: more.add((u,v))
  visited.update(more);frontier=more
 results['ringIsolatesAllThree']=True
 setup('escape');cell('D11').tap();assert '入堡胜着' in cell('A11').get_attribute('aria-label') and '入堡胜着' not in cell('C11').get_attribute('aria-label');cell('C11').tap();expect(p.locator('#status')).to_have_text('攻方行棋');results['edgeTowardsFort']=route()
 setup('escape');move('D11','A11');expect(p.locator('#status')).to_have_text('守方胜利');assert p.locator('.sq.trail').count()==4
 setup('fork');move('D3','D6');before=entries();agree();after=entries();assert after[0]==before[0] and '夹吃 2' in after[0] and '和局' in after[1]
 p.locator('#back').tap();assert p.locator('.sq.capture').count()==2;expect(p.locator('#status')).to_have_text('攻方行棋');p.locator('#forward').tap();expect(p.locator('#status')).to_have_text('双方和局')
 p.reload();assert entries()==after;results['onePlyAgreement']=after
 setup('opening');agree();assert len(entries())==1 and '和局' in entries()[0];p.locator('#back').tap();expect(p.locator('#status')).to_have_text('攻方行棋');p.locator('#forward').tap();expect(p.locator('#status')).to_have_text('双方和局');p.reload();results['zeroPlyAgreement']=p.locator('#position').inner_text()
 with p.expect_download() as dl:p.locator('#savebtn').tap()
 doc=json.loads(Path(dl.value.path()).read_text());assert doc['draw'] and doc['moves']==[];results['zeroPlyExport']=doc
 assert not errors,errors
 results['pageErrors']=errors
 (args.output/'ui-final-probe.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
 browser.close()
server.shutdown()
