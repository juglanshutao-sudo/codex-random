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
  p=page(16,1280,900);p.locator('#play:enabled').wait_for();p.locator('#play').click()
  p.wait_for_function("Number(document.querySelector('#elapsed').textContent)>1");prior=p.locator('#elapsed').inner_text();p.locator('[data-gen="4"]').click();p.wait_for_function("document.querySelector('#transport-state').textContent==='播放中'");after=p.locator('#elapsed').inner_text();p.locator('#play').click()
  mem=io.BytesIO()
  with wave.open(mem,'wb') as f:
   f.setparams((1,2,16000,0,'NONE','PCM'));f.writeframes(array.array('h',(round(5000*math.sin(i*2*math.pi*330/16000)) for i in range(128000))).tobytes())
  fixture=dict(name='eight-second-note.wav',mimeType='audio/wav',buffer=mem.getvalue())
  p.locator('#local').set_input_files(fixture);p.wait_for_function("document.querySelector('#transport-state').textContent==='计算中'");p.locator('#room').select_option('booth');p.locator('#play:enabled').wait_for()
  observed=[p.locator(k).inner_text() for k in ['#source-name','#source-desc','#room-notes']]
  shot(16,p,'room-after-import');p.locator('#local').set_input_files(fixture);p.wait_for_function("document.querySelector('#source-name').textContent==='eight-second-note.wav'");p.locator('#play:enabled').wait_for();control=p.locator('#source-desc').inner_text()
  out(16,dict(viewport=[1280,900],beforeGenerationChangeSeconds=prior,immediateFourthGenSeconds=after,requestedImport='eight-second-note.wav',thenNewRoom='booth',afterBothActions=observed,isolatedImportControl=control))
  browser.close()
 server.shutdown()
if __name__=='__main__':main()
