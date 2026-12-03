from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import json, shutil, wave, io, math, array
import argparse
parser=argparse.ArgumentParser(description='Reproduce V1 reviewer observations in Chromium.')
parser.add_argument('project', type=Path)
parser.add_argument('output', type=Path)
args=parser.parse_args()
base=args.project.resolve().parent
output=args.output.resolve();output.mkdir(exist_ok=True,parents=True)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
def main():
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=base));Thread(target=server.serve_forever,daemon=True).start()
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
  def page(n,width=390,height=844):
   c=browser.new_context(viewport={'width':width,'height':height},is_mobile=width<500,has_touch=width<500,device_scale_factor=1)
   p=c.new_page(); p.goto(f'http://127.0.0.1:{server.server_port}/{args.project.resolve().name}/'); return p
  def out(n,d): (output/'ui-probe.json').write_text(json.dumps(dict(reviewer='/root/review_ui',base='8c6d611e18245410008b992cd0ca9735447b0ff5',chromium=browser.version,**d),ensure_ascii=False,indent=2)+'\n')
  def shot(n,p,s): p.screenshot(path=output/f'ui-{s}.png')
  p=page(13);p.locator('[data-seed="E"]').wait_for()
  def pt(l):
   return p.locator(f'[data-seed="{l}"] circle').first.evaluate('(e)=>{let s=e.ownerSVGElement,m=s.getScreenCTM(),q=new DOMPoint(+e.getAttribute("cx"),+e.getAttribute("cy")).matrixTransform(m);return [q.x,q.y]}')
  s,t=pt('C'),pt('D');p.mouse.move(*s);p.mouse.down();p.mouse.move(*t,steps=12);p.mouse.up()
  err=p.locator('#status').inner_text();dash=p.locator('#art [stroke-dasharray]').count();shot(13,p,'rejected-path')
  p.locator('#back').click();before=p.locator('#count-moves').inner_text();p.locator('#board').focus();p.keyboard.press('ArrowRight');after=p.locator('#count-moves').inner_text()
  p.locator('#return').click();p.locator('#new-board').click();p.locator('[data-size="2"]').click();p.locator('#start').click();p.locator('#tap').click()
  a,b=pt('A'),pt('B')
  p.touchscreen.tap(*[int(z) for z in a]);p.touchscreen.tap(round(a[0]+10),round(a[1]-5))
  near=p.locator('#status').inner_text();p.touchscreen.tap(*[round(z) for z in a]);p.touchscreen.tap(*[round(z) for z in b]);p.locator('#midpoint').click()
  out(13,dict(viewport=[390,844],rejectedStroke='C straight to D in 双叶湾',message=err,dashedDraftsAfterRejection=dash,reviewBeforeKeyboardRight=before,reviewAfterKeyboardRight=after,nearAInTapModeCssOffset=[10,-5],nearTapMessage=near,legalFollowupMoveCount=p.locator('#count-moves').inner_text()))
  p.context.close()
  browser.close()
 server.shutdown()
if __name__=='__main__':main()
