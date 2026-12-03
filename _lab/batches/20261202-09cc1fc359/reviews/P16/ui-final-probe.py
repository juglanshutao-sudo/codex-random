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
 p.add_init_script('''window.starts=[];const native=AudioBufferSourceNode.prototype.start;AudioBufferSourceNode.prototype.start=function(...args){const b=this.buffer.getChannelData(0);window.starts.push({offset:args[1]||0,n:b.length,gap:b.length===28480?Math.max(...b.slice(12800,15680).map(Math.abs)):null,peak:Math.max(...b.slice(0,12800).map(Math.abs)),peakB:b.length===28480?Math.max(...b.slice(15680).map(Math.abs)):null});return native.apply(this,args)}''')
 go();p.locator('#play:enabled').wait_for();p.locator('#play').tap();p.wait_for_function("Number(document.querySelector('#elapsed').textContent)>1");before=float(p.locator('#elapsed').inner_text());p.locator('[data-gen="4"]').tap();p.wait_for_function("window.starts.length===2");carried=p.evaluate('window.starts[1].offset');assert carried>=before-.1 and carried<before+.65
 p.locator('#play').tap();mem=io.BytesIO()
 with wave.open(mem,'wb') as w:
  w.setparams((1,2,16000,0,'NONE','PCM'));w.writeframes(array.array('h',(round(6200*math.sin(2*math.pi*i*220/16000)) for i in range(128000))).tobytes())
 p.locator('#local').set_input_files(dict(name='review-eight.wav',mimeType='audio/wav',buffer=mem.getvalue()))
 p.wait_for_function("document.querySelector('#transport-state').textContent==='计算中'");p.locator('#room').select_option('booth');p.locator('#room').select_option('cistern')
 p.locator('#play:enabled').wait_for();expect(p.locator('#source-name')).to_have_text('review-eight.wav');assert p.locator('#room').input_value()=='cistern'
 p.locator('[data-gen="8"]').tap();p.locator('#seek').fill('2.13');p.locator('#compare').tap();p.wait_for_function("window.starts.at(-1).n===28480");p.wait_for_function("document.querySelector('#transport-state').textContent.includes('第 8 代')")
 image('same-point');buffer=p.evaluate('window.starts.at(-1)');assert buffer['gap']==0 and min(buffer['peak'],buffer['peakB'])>1e-5
 p.wait_for_function("document.querySelector('#compare').getAttribute('aria-pressed')==='false'");expect(p.locator('#seek')).to_have_value('2.13')
 results.update(beforeSwitchSeconds=before,carriedSeconds=carried,afterOverlappingInput=[p.locator('#source-name').inner_text(),p.locator('#source-desc').inner_text(),p.locator('#room').input_value()],abAt=2.13,abBuffer=buffer,preservedAfterAB=p.locator('#seek').input_value())
 assert not errors,errors
 results['pageErrors']=errors
 (args.output/'ui-final-probe.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
 browser.close()
server.shutdown()
