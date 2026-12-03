"""Operate the real browser interface. Optional --capture PATH writes screenshots.
Requires Chromium, Python Playwright, and a local listening socket."""
import argparse, datetime, functools, http.server, json, os, pathlib, shutil, threading
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
args=argparse.ArgumentParser()
args.add_argument('--capture',type=pathlib.Path)
args=args.parse_args()
if args.capture: args.capture.mkdir(parents=True,exist_ok=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
def screenshot(page,name):
    if args.capture: page.screenshot(path=args.capture/(name+'.png'),full_page=True)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1280,'height':850},device_scale_factor=1)
    errors=[];page.on('pageerror',lambda ex:errors.append(str(ex)))
    page.goto(url);page.wait_for_load_state('networkidle')
    screenshot(page,'desktop')
    page.locator('#sound').click()
    page.wait_for_function('document.querySelector("#sound").getAttribute("aria-pressed")==="true"')
    page.evaluate('''() => {
      window.playedSamples=[];
      const old=AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start=function(when,offset,duration){
        window.playedSamples.push([offset,duration]);
        return old.apply(this,arguments);
      };
    }''')
    phone=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,reduced_motion='reduce',is_mobile=True,has_touch=True)
    phone.goto(url);phone.wait_for_load_state('networkidle');screenshot(phone,'narrow')
    assert phone.evaluate('document.documentElement.scrollWidth === innerWidth')
    phone.locator('#go').tap();phone.locator('#pause').tap();phone.locator('#motor').tap()
    assert 'Standby motor started' in phone.locator('#status').inner_text()
    phone.close()
    now=datetime.datetime(2025,1,1,tzinfo=datetime.timezone.utc)
    page.clock.install(time=now);page.clock.pause_at(now+datetime.timedelta(seconds=2))
    def click(sel):page.locator(sel).evaluate('(b)=>b.click()')
    click('#go');click('#pause');click('#step')
    assert page.locator('#time').inner_text()=='0:00.00'
    # The next unsampled tick is 1. Advance captured UI by integer frame counts.
    def frames(n):page.evaluate('(n)=>{for(let i=0;i<n;i++)document.querySelector("#step").click()}',n)
    frames(115);page.keyboard.press('m');frames(74);page.keyboard.press('c');frames(9)
    screenshot(page,'active')
    frames(97);page.keyboard.press('m');frames(78);page.keyboard.press('c');frames(102)
    assert 'Print held together' == page.locator('#verdict').inner_text()
    assert '100/100' in page.locator('#marks').inner_text()
    click('#joinList article:nth-child(2) .inspect-join');assert 'source frame 0' in page.locator('#source').inner_text()
    click('#prev');assert 'source frame 183' in page.locator('#source').inner_text()
    page.locator('#manual summary').click()
    with page.expect_download() as download:click('#export')
    actions=json.loads(pathlib.Path(download.value.path()).read_text())
    page.reload();page.wait_for_load_state('networkidle');click('#restore')
    assert '100/100' in page.locator('#marks').inner_text()
    page.locator('#load').set_input_files(str(ROOT/'examples/ferry-late.json'))
    page.wait_for_function('document.querySelector("#marks").textContent.includes("70/100")')
    assert 'source frame 6' in page.locator('#source').inner_text()
    click('#prev');assert 'tail past picture' in page.locator('#source').inner_text()
    click('#watch');page.clock.run_for(180);click('#watch')
    assert page.evaluate('window.playedSamples?.length || 0')==0  # reload resets the test observer
    click('#sound')
    page.wait_for_function('document.querySelector("#sound").getAttribute("aria-pressed")==="true"')
    page.evaluate('''() => {window.audioEvents=[];const start=AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start=function(when,offset,duration){
        window.audioEvents.push([offset,duration]);return start.apply(this,arguments);
      };}''')
    click('#joinList .inspect-join >> nth=0');click('#watch');page.clock.run_for(180);click('#watch')
    audio_events=page.evaluate('window.audioEvents')
    assert audio_events and abs(audio_events[0][0]-202/24)<1e-8 and abs(audio_events[0][1]-1/24)<1e-8
    screenshot(page,'report')
    page.locator('#load').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{"film":"wrong"}'})
    page.wait_for_function('document.querySelector("#filemsg").textContent.includes("Could not open")')
    assert '70/100' in page.locator('#marks').inner_text()
    click('#again');page.locator('#films').select_option('glass');click('#go')
    page.clock.fast_forward(60000);page.clock.run_for(30)
    assert page.locator('#verdict').inner_text()=='A join broke through'
    assert not errors, errors
    print(json.dumps({'desktop':[1280,850],'narrow':[390,844],'narrowOverflow':False,'manualKeyboardShow':actions,'perfectScore':100,'lateImportScore':70,'emptyGlassShow':'loss','exportReloadRestore':True,'rejectedMalformedInput':True,'firstLateAudioSlice':audio_events[0],'pageErrors':errors},indent=2))
    browser.close()
server.shutdown()
