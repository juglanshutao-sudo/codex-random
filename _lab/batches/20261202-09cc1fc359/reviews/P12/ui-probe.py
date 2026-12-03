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
  p=page(12);p.locator('#film button').first.wait_for()
  r=p.locator('#canvas').bounding_box();inks=p.locator('#palette').bounding_box()
  p.locator('#new').click();p.locator('#nw').fill('8');p.locator('#nh').fill('8');p.locator('#confirm').click();p.locator('#palette button').nth(1).click();p.evaluate('window.scrollTo(0,0)')
  r2=p.locator('#canvas').bounding_box();x,y=r2['x']+r2['width']/16,r2['y']+r2['height']/16
  p.mouse.click(x,y);first=json.loads(p.evaluate("localStorage.getItem('cycle-plates-v1')"))['pixels'][0]
  p.locator('#fill').click()
  for k in range(40): p.mouse.click(x,y)
  for k in range(40): p.locator('#undo').click()
  after=json.loads(p.evaluate("localStorage.getItem('cycle-plates-v1')"))['pixels'][0]
  out(12,dict(viewport=[390,844],exampleRenderedWidth=r['width'],examplePixels=160,cssPixelsPerLogicalPixel=r['width']/160,paletteY=inks['y'],paletteBottom=inks['y']+inks['height'],blankSize='8x8',afterRealEdit=first,after40NoOpFillsAnd40Undos=after,undoDisabled=p.locator('#undo').is_disabled(),originalPixelIndex=0))
  p.context.close()
  browser.close()
 server.shutdown()
if __name__=='__main__':main()
