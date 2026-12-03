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
 results={'reviewer':'/root/review_ui','commit':'7c651ea70ffbbded5de4714ff1230cfdf1478aa9','chromium':browser.version,'viewport':[390,844]}
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 def go():p.goto(f'http://127.0.0.1:{server.server_port}/')
 def image(name):p.screenshot(path=args.output/('ui-final-'+name+'.png'),full_page=True)
 go();p.locator('[data-seed="E"]').wait_for()
 def pos(x,y):return p.locator('#board').evaluate('(s,v)=>{const q=new DOMPoint(...v).matrixTransform(s.getScreenCTM());return [q.x,q.y]}',[x,y])
 def touch(x,y):
  a,b=pos(x,y);p.touchscreen.tap(a,b)
 def free():
  p.locator('#new-board').tap();p.locator('[data-size="2"]').tap();p.locator('#start').tap();p.locator('#tap').tap()
 p.locator('#back').tap();p.locator('#back').tap();expect(p.locator('#count-moves')).to_have_text('1');p.locator('#board').focus();p.keyboard.press('ArrowRight');expect(p.locator('#count-moves')).to_have_text('2');p.keyboard.press('ArrowLeft');expect(p.locator('#count-moves')).to_have_text('1');p.locator('#return').tap();expect(p.locator('#count-moves')).to_have_text('3')
 results['reviewArrowCounts']=[1,2,1,3]
 free();ax,ay=pos(215,176);p.touchscreen.tap(ax,ay);p.touchscreen.tap(ax+10,ay-5);expect(p.locator('#status')).to_contain_text('已放置折点');assert p.locator('#undo').is_visible() and not p.locator('#midpoint').is_visible()
 p.locator('#undo').tap();touch(445,184);p.locator('#midpoint').tap();expect(p.locator('#count-moves')).to_have_text('1');results['nearOriginalOffset']={'delta':[10,-5],'legalMoveAfterUndo':1}
 free()
 for a,b in [(215,176),(230,110),(330,110),(300,210),(280,70),(445,184)]:touch(a,b)
 conflict=p.locator('[data-conflict]');expect(conflict).to_be_visible();expect(p.locator('#status')).to_contain_text('自身');expect(p.locator('#count-moves')).to_have_text('0')
 point=conflict.get_attribute('transform');import re
 coords=list(map(float,re.findall(r'[-+]?\d+(?:\.\d+)?',point)));assert abs(coords[0]-285.714)<4 and abs(coords[1]-110)<4
 image('self-contact');p.locator('#rewind').tap();expect(conflict).to_have_count(0)
 touch(445,184);expect(p.locator('#midpoint')).to_be_visible();p.locator('#midpoint').tap();expect(p.locator('#count-moves')).to_have_text('1')
 doc=json.loads(p.evaluate("localStorage.getItem('sprout-atlas.score.v1')"));path=doc['extra'][0]['path']
 assert len(path)==5 and all(math.dist(a,b)<4 for a,b in zip(path,[(215,176),(230,110),(330,110),(300,210),(445,184)]))
 p.reload();expect(p.locator('#count-moves')).to_have_text('1')
 results.update(selfContactActual=coords,selfContactExpectedApprox=[285.714,110],actualLegalFinalPath=path,afterReload=1)
 assert not errors,errors
 results['pageErrors']=errors
 (args.output/'ui-final-probe.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
 browser.close()
server.shutdown()
