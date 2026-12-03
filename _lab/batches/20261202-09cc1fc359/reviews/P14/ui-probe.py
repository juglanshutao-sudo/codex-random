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
  p=page(14);p.locator('[data-cell="F6"]').wait_for()
  def setup(k):
   p.locator('#setupbtn').click();p.select_option('#start',k);p.select_option('#opponent','duo');p.locator('#config .primary').click()
  def move(a,b):
   p.locator(f'[data-cell="{a}"]').click();p.locator(f'[data-cell="{b}"]').click()
  setup('ring');move('F10','F9');miss=dict(turn=p.locator('#status').inner_text(),cue=p.locator('#cue').inner_text(),highlightedRing=p.locator('.sq.ring').count());shot(14,p,'open-gap')
  setup('ring');move('F10','F8');closed=dict(turn=p.locator('#status').inner_text(),ring=p.locator('.sq.ring').count())
  setup('escape');move('D11','C11');edge=dict(turn=p.locator('#status').inner_text(),cue=p.locator('#cue').inner_text())
  setup('escape');move('D11','A11');fort=dict(turn=p.locator('#status').inner_text(),trail=p.locator('.sq.trail').count())
  setup('fork');move('D3','D6');pre=p.locator('#log .entry').inner_text();p.locator('#drawbtn').click();p.locator('#confirmAction').click();post=p.locator('#log .entry').inner_text()
  p.locator('#back').click();p.locator('#forward').click()
  out(14,dict(viewport=[390,844],ringNearMiss=miss,closedRing=closed,edgeOnly=edge,cornerWin=fort,forkLogBeforeAgreement=pre,forkLogAfterAgreement=post,recordPosition=p.locator('#position').inner_text(),replayTurn=p.locator('#status').inner_text()))
  p.context.close()
  browser.close()
 server.shutdown()
if __name__=='__main__':main()
