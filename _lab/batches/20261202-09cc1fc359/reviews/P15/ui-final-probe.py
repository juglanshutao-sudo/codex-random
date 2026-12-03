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
 go();p.locator('#newgame').tap();p.select_option('#start','fork');p.locator('#accept').tap()
 cell=lambda n:p.locator(f'[data-cell="{n}"]')
 cell(7).tap();cell(34).tap();p.locator('#swap').tap();expect(p.locator('#barInfo')).to_contain_text('2/4');cell(35).tap()
 assert not p.locator('#confirm').is_visible() and not p.locator('#walk').is_visible() and p.locator('[data-route]').count()==0
 expect(p.locator('#barTitle')).to_contain_text('B5');expect(p.locator('#cursor')).to_have_text('0 / 0');results['rejectedF1']={'bar':p.locator('#barTitle').inner_text(),'confirm':False,'pathCount':0,'plies':0}
 cell(34).tap();p.locator('#swap').tap()
 slider=p.locator('#step');slider.focus();p.keyboard.press('Home');legs=[]
 for i in range(int(slider.get_attribute('max'))+1):
  if i:p.keyboard.press('ArrowRight')
  legs.append([p.locator('#station').inner_text(),p.locator('[data-route]').get_attribute('d')])
  if '内环' in legs[-1][0]:image('arc-step')
 assert legs[0][0]=='起点 · B5' and any('右上内环' in s for s,d in legs) and 'E1' in legs[-1][0] and len({d for s,d in legs})==len(legs)
 p.locator('#confirm').tap();expect(p.locator('#turn')).to_have_text('青方胜')
 p.locator('#first').tap();assert not p.locator('#walk').is_visible();p.locator('#last').tap();expect(p.locator('#station')).to_have_text(legs[-1][0]);slider.focus();p.keyboard.press('Home');expect(p.locator('#station')).to_have_text(legs[0][0])
 results.update(legs=legs,winningPly=p.locator('#cursor').inner_text(),ending=p.locator('#turn').inner_text(),replay=True)
 assert not errors,errors
 results['pageErrors']=errors
 (args.output/'ui-final-probe.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
 browser.close()
server.shutdown()
