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
 results={'reviewer':'/root/review_ui','commit':'daee5f4b9368bcd9c00681c6fdbb0b0e58f8219f','chromium':browser.version,'viewport':[390,844]}
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 def go():p.goto(f'http://127.0.0.1:{server.server_port}/')
 def image(name):p.screenshot(path=args.output/('ui-final-'+name+'.png'),full_page=True)
 go();p.locator('#film button').first.wait_for()
 p.locator('#new').tap();p.locator('#nw').fill('8');p.locator('#nh').fill('8');p.locator('#confirm').tap()
 p.locator('#nearInk').tap();p.locator('#quickColors button').nth(1).tap();p.locator('#canvas').scroll_into_view_if_needed()
 r=p.locator('#canvas').bounding_box();xy=(r['x']+r['width']/16,r['y']+r['height']/16)
 p.touchscreen.tap(*xy);p.locator('#fill').tap()
 for _ in range(40):p.touchscreen.tap(*xy)
 def pixel():return json.loads(p.evaluate("localStorage.getItem('cycle-plates-v1')"))['pixels'][0]
 assert pixel()==1;p.locator('#undo').tap();assert pixel()==0;results['after40NoOpFillsAndOneUndo']=pixel()
 p.locator('#new').tap();p.select_option('#scene','arcade');p.locator('#confirm').tap()
 p.locator('#zoomIn').tap();m=p.locator('#mapButton').bounding_box();p.touchscreen.tap(m['x']+m['width']-1,m['y']+m['height']-1)
 assert p.locator('#east').is_disabled() and p.locator('#south').is_disabled()
 p.locator('#west').tap();p.locator('#north').tap()
 dims=p.locator('#cells button').last.bounding_box()
 points=[]
 for i,ink in [(18,22),(19,23)]:
  p.locator('#lensInk').tap();p.locator('#quickColors button').nth(ink).tap()
  cell=p.locator('#cells button').nth(i);x,y=int(cell.get_attribute('data-x')),int(cell.get_attribute('data-y'));cell.tap();points.append([x,y,ink])
 assert points[1][0]==points[0][0]+1 and points[1][1]==points[0][1]
 image('edge-loupe');p.locator('#exitLoupe').tap()
 with p.expect_download() as d:p.locator('#save').tap()
 data=json.loads(Path(d.value.path()).read_text());assert all(data['pixels'][y*data['width']+x]==k for x,y,k in points)
 p.reload();p.locator('#film button').first.wait_for();assert json.loads(p.evaluate("localStorage.getItem('cycle-plates-v1')"))['pixels']==data['pixels']
 results.update(adjacent=points,cellCssSize=[dims['width'],dims['height']],nearPaletteFirstViewport=p.locator('#nearInk').bounding_box()['y']<844,width=p.evaluate('document.documentElement.scrollWidth'),roundtrip=True)
 assert not errors,errors
 results['pageErrors']=errors
 (args.output/'ui-final-probe.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
 browser.close()
server.shutdown()
