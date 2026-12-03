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
  p=page(15);p.locator('#newgame').click();p.select_option('#start','fork');p.locator('#accept').click()
  def cell(n):return p.locator(f'[data-cell="{n}"]')
  cell(7).tap();cell(34).tap();p.locator('#swap').tap();prior=p.locator('#barInfo').inner_text()
  cell(35).tap();note=p.locator('#notice').inner_text();active=p.locator('#confirm').is_visible();after=p.locator('#barTitle').inner_text()
  shot(15,p,'stale-target');p.locator('#confirm').tap();out(15,dict(viewport=[390,844],fromCell='B5',previewTarget='E1',previewInfo=prior,lastTapped='F1',afterTapMessage=note,confirmVisibleAfterRejectedTap=active,titleStillShown=after,confirmedTurn=p.locator('#turn').inner_text(),saved=json.loads(p.evaluate("localStorage.getItem('loopward.game.v1')"))))
  p.context.close()
  browser.close()
 server.shutdown()
if __name__=='__main__':main()
