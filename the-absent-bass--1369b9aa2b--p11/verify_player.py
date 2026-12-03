"""Exercise actual Web Audio output and capture both responsive layouts using Chromium."""
import argparse
import functools
import http.server
import json
import shutil
import threading
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=Path(tempfile.gettempdir())/'absent-bass-player')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT.parent))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/{ROOT.name}/index.html'
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which('chromium') or None,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1200,'height':960})
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.add_init_script("""const original=AudioNode.prototype.connect;
        AudioNode.prototype.connect=function(...a){
          if(a[0]===this.context.destination){
            if(!window.meter){window.meter=this.context.createAnalyser();meter.fftSize=2048;}
            original.call(this,meter);
          }
          return original.apply(this,a);
        };
        window.rms=()=>{const samples=new Float32Array(meter.fftSize);meter.getFloatTimeDomainData(samples);return Math.sqrt(samples.reduce((a,x)=>a+x*x,0)/samples.length)};""")
        page.goto(url);page.wait_for_function('score.length===3')
        page.screenshot(path=args.output/'desktop.png',full_page=True)
        seek=lambda n:page.locator('#seek').evaluate('(e,t)=>{e.value=t;e.dispatchEvent(new Event("input"));}',n)
        def run():page.locator('#play').click();page.wait_for_function('playing');page.wait_for_timeout(160)
        def level(): return page.evaluate('rms()')
        # Start within the long unison entry to permit sequential comparisons with both sounding.
        seek(16);run(); both=level();assert both>.012,both
        page.locator('#felt').click();page.wait_for_timeout(100);reed=level();assert reed>.01
        page.locator('#reed').click();page.wait_for_timeout(180);silent=level();assert silent<.0005,silent
        page.locator('#felt').click();page.wait_for_timeout(100);felt=level();assert felt>.01
        page.locator('#play').click();assert not page.evaluate('playing')
        page.locator('#save').click();saved=page.evaluate('saved()')
        page.reload();page.locator('#replay').click();page.wait_for_function('playing')
        assert page.evaluate('cues')==saved['cues']
        seek(17.9);page.wait_for_function('playing');assert page.locator('#reed').get_attribute('aria-pressed')=='false'
        page.locator('#skip').click();page.locator('#ref').click();page.wait_for_timeout(150);ref=level();assert ref>.02 and not page.evaluate('playing')
        page.locator('nav button').nth(1).click();seek(1.7);run();assert level()>.005
        page.locator('nav button').nth(2).click();seek(4);run();assert level()>.005
        seek(27.6);page.wait_for_function('playing');page.wait_for_function('!playing')
        assert '结束' in page.locator('#status').inner_text()
        page.set_viewport_size({'width':360,'height':740})
        page.locator('nav button').first.click()
        page.screenshot(path=args.output/'mobile.png',full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
        page.locator('#play').focus();page.keyboard.press('Enter');page.wait_for_function('playing')
        page.locator('#play').click()
        page.evaluate('localStorage.setItem("absent-bass.performance.v1","{")');page.reload()
        page.wait_for_function('score.length===3')
        assert page.locator('#replay').is_disabled()
        page.route('**/*.flac',lambda route:route.fulfill(status=404,body=''))
        page.locator('#play').click();page.wait_for_function('document.getElementById("status").textContent.includes("未能读取")')
        page.unroute('**/*.flac');run()
        assert not errors,errors
        log={'browser':browser.version,'real_output_rms':dict(pair=both,reed=reed,muted=silent,felt=felt,reference=ref),
             'play_pause_seek':True,'all_movements_played':True,'saved_replay_after_reload':saved,
             'narrow_overflow_px':0,'keyboard_play':True,'ending':True,'damaged_storage_rejected':True,
             'missing_stem_retry':True,'uncaught_errors':errors}
        (args.output/'browser.json').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(log,ensure_ascii=False));browser.close()
    server.shutdown()
if __name__=='__main__':main()
