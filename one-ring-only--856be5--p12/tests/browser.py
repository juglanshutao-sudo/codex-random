"""Run from anywhere: python tests/browser.py. Uses the installed Chromium executable."""
import argparse
import json
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, default=BASE/'evidence')
args = parser.parse_args()
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(BASE)))
threading.Thread(target=server.serve_forever,daemon=True).start()
origin=f'http://127.0.0.1:{server.server_port}'
url=origin+'/index.html'
def only_local(route):
    if route.request.url.startswith(origin+'/'):
        route.continue_()
    else:
        route.abort()
errors = []
scripts = [[1,0,2,0], [0,1,0,2,1], [1,0,0,0,2,3], [0,0,2,3,0,1], [3,2,0,2,0,0,1], [0,3,3,0,2,0,0,1]]
notes = []
audio_measurements = {}
def cell(p,t,k):
    return p.locator(f'#score [data-beat="{t}"][data-track="{k}"]')
def sources(p,t):
    p.locator(f'#score [data-beat="{t}"][data-row="0"]').click()
def capture(p,name,full=False):
    p.screenshot(path=str(out/(name+'.png')), full_page=full, animations='disabled')
def play_score(p,score):
    for i,mask in enumerate(score):
        for k in [0,1]:
            if mask & (1<<k): cell(p,i,k).click()
def check(test,label):
    assert test, label
    notes.append(label)
def instrument_audio(context):
    context.add_init_script("""
    window.probe = {events:[], peak:0};
    const baseGain = AudioContext.prototype.createGain;
    AudioContext.prototype.createGain = function(){
      const gain = baseGain.call(this);
      if (!window.echoMeter) {
        const m = this.createAnalyser(); m.fftSize=512; window.echoMeter=m;
        const data=new Float32Array(512);
        setInterval(()=>{m.getFloatTimeDomainData(data); for(const x of data) probe.peak=Math.max(probe.peak,Math.abs(x));},8);
      }
      gain.connect(window.echoMeter);
      return gain;
    };
    const scheduled = new WeakMap();
    const paramSet = AudioParam.prototype.setValueAtTime;
    AudioParam.prototype.setValueAtTime = function(v,t){scheduled.set(this,v); return paramSet.call(this,v,t)};
    const oldStart = OscillatorNode.prototype.start;
    OscillatorNode.prototype.start = function(...args){probe.events.push([this.type,scheduled.get(this.frequency)]);return oldStart.apply(this,args)};
    """)
with sync_playwright() as pw:
    chromium = pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'), args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
    ctx = chromium.new_context(viewport={'width':1366,'height':900}, locale='zh-CN')
    ctx.route("**/*",only_local)
    instrument_audio(ctx)
    page=ctx.new_page()
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(url)
    check(page.locator('#chapter-name').inner_text()=='两声过廊','loopback-only entry loads the opening puzzle')
    page.locator('#how').click()
    check(page.locator('#help').is_visible(),'rules dialog opens')
    page.keyboard.press('Escape')
    cell(page,0,0).focus()
    page.keyboard.press('Space')
    page.keyboard.press('ArrowRight')
    check(cell(page,1,0).evaluate('e=>e===document.activeElement'),'keyboard toggles and moves focus')
    page.keyboard.press('Enter')
    check('库存已用完' in page.locator('#message').inner_text(),'inventory refusal preserves original score')
    page.reload()
    check(cell(page,0,0).get_attribute('aria-pressed')=='true','draft restores after offline reload')
    page.locator('#hint').click()
    check('第 3 拍' in page.locator('#message').inner_text(),'hint locates first remaining correction')
    cell(page,2,1).click()
    check('用了 2 击' in page.locator('#message').inner_text(),'opening puzzle solved via normal controls')
    page.locator('#speed').select_option('150')
    for mode,frequency in [('lamp',660),('A',174.6),('B',392),('both',392)]:
        page.locator('#mix').select_option(mode)
        page.evaluate('probe.events=[];probe.peak=0')
        page.locator('#play').click()
        page.wait_for_function("document.querySelector('#message').textContent.includes('回放结束') && document.querySelector('#play').textContent.includes('试听')",timeout=8000)
        events=page.evaluate('probe.events')
        audio_measurements[mode]={'events':events,'peak':page.evaluate('probe.peak')}
        expected={'lamp':4,'A':2,'B':2,'both':4}[mode]
        check(len(events)==expected and any(abs(f-frequency)<1 for _,f in events) and page.evaluate('probe.peak')>.001,'real Web Audio output '+mode+' / '+str(expected)+' oscillators')
    page.locator('#mute').click(); page.evaluate('probe.events=[]')
    page.locator('#reset').click(); page.locator('#replay').click()
    page.wait_for_function("document.querySelector('#message').textContent.includes('回放结束')",timeout=8000)
    check(page.evaluate('!probe.events.length') and cell(page,0,0).get_attribute('aria-pressed')=='false','muted replay advances through tails and restores edited draft')
    for i,score in enumerate(scripts[1:],1):
        page.locator('#level').select_option(str(i))
        play_score(page,score)
        count=sum((x&1)+(x>>1) for x in score)
        check(f'用了 {count} 击，最省 {count} 击' in page.locator('#message').inner_text(),f'chapter {i+1} solved including tail beats at optimum {count}')
        if i==1:
            sources(page,3)
            check('2 次到达' in page.locator('#beat-summary').inner_text() and '回声' in page.locator('#origins').inner_text(),'coincident arrivals display both origins and extinguish the lamp')
            page.evaluate('scrollTo(0,0)');capture(page,'desktop')
        if i==5:
            sources(page,11);page.evaluate('scrollTo(0,0)');capture(page,'finale',True)
    page.locator('.exchange summary').click()
    page.locator('#export').click()
    code=json.loads(page.locator('#code').input_value())
    check(code['score']==scripts[-1],'export includes authored puzzle and current score')
    page.locator('#code').fill('{');page.locator('#import').click()
    check('载入失败' in page.locator('#io-status').inner_text(),'invalid JSON yields a recoverable error')
    page.locator('#code').fill(json.dumps({**code,'score':[3]}));page.locator('#import').click()
    check('score 长度' in page.locator('#io-status').inner_text(),'invalid score rejected')
    impossible={'slots':2,'kernels':[[0,1],[0,2]],'stock':[0,0],'target':'0001'}
    page.locator('#code').fill(json.dumps(impossible));page.locator('#import').click()
    check('无解' in page.locator('#io-status').inner_text() and page.locator('#answer').is_disabled(),'custom tail-only impossible challenge detected')
    page.locator('#code').fill(json.dumps(code));page.locator('#import').click()
    page.locator('#answer').click()
    check('最省 6 击' in page.locator('#io-status').inner_text(),'imported score is playable and answer can be inspected')
    page.reload()
    check(page.locator('#level').input_value()=='6' and page.locator('#replay').is_enabled(),'custom puzzle and solved replay restored after reload')
    page.locator('#level').select_option('0')
    if page.locator('#reset').is_enabled(): page.locator('#reset').click()
    page.locator('.exchange').evaluate('el=>el.open=true')
    play_score(page,scripts[0])
    page.locator('#export').click()
    clone=json.loads(page.locator('#code').input_value())
    clone.update(name='副本',score=[0,0,0,0])
    page.locator('#code').fill(json.dumps(clone));page.locator('#import').click()
    check(page.locator('#replay').is_disabled(),'new custom copy starts with independent personal record')
    cell(page,1,0).click()
    page.locator('#level').select_option('0')
    check(page.locator('#matches').inner_text()=='6 / 6 拍吻合','opening a same-content custom copy preserves authored draft')
    page.reload()
    check(cell(page,0,0).get_attribute('aria-pressed')=='true','authored draft survives reload after copy')
    del clone['score']
    page.locator('.exchange').evaluate('el=>el.open=true')
    page.locator('#code').fill(json.dumps(clone));page.locator('#import').click()
    check(cell(page,1,0).get_attribute('aria-pressed')=='true','reimport without score resumes only the custom draft')
    page.locator('#reset').click()
    page.reload()
    check(cell(page,1,0).get_attribute('aria-pressed')=='false','restart of imported draft persists')
    page.locator('#level').select_option('1')
    page.locator('#compare').click()
    check('2 份' in page.locator('#analysis').inner_text(),'two optimum scores are counted')
    check('第 02 拍' in page.locator('#analysis').inner_text() and '首击' in page.locator('#analysis').inner_text(),'alternative optimal first track identified')
    page.locator('#difference').select_option('3')
    check('2 次' in page.locator('#explain').inner_text() and '0 次' in page.locator('#explain').inner_text(),'two strikes cancel vs silence on beat four')
    capture(page,'alternate-scores')
    page.keyboard.press('Escape')
    check(page.locator('#matches').inner_text()=='7 / 7 拍吻合','studying both optimum scores leaves personal draft intact')
    sources(page,3)
    page.locator('#origins button').first.click()
    check(cell(page,1,0).evaluate("e=>e===document.activeElement && e.classList.contains('traced')"),'first of two sources locates the original wooden strike')
    page.locator('#return-beat').click()
    page.locator('#origins button').last.click()
    check(cell(page,3,1).evaluate("e=>e===document.activeElement && e.classList.contains('traced')"),'second of two sources locates the brass strike')
    # V1 archives keyed by content had no provenance for a stored identical
    # copy. Recover its last saved snapshot for both owners, then edit one.
    legacy={**clone,'score':scripts[0]}
    page.evaluate("""l=>{
      const key=JSON.stringify([l.slots,l.kernels,l.stock,l.target])
      localStorage.setItem('echo-theatre-v1',JSON.stringify({index:6,custom:l,drafts:{[key]:l.score},wins:{[key]:l.score}}))
    }""",legacy)
    page.reload()
    check(page.locator('#matches').inner_text()=='6 / 6 拍吻合','V1 last known custom snapshot migrates')
    page.locator('#reset').click()
    page.locator('#level').select_option('0')
    check(page.locator('#matches').inner_text()=='6 / 6 拍吻合' and page.locator('#replay').is_enabled(),'migration protects the recoverable original after restarting its copy')
    page.locator('#compare').click()
    check('1 份最省谱' in page.locator('#analysis').inner_text() and page.locator('.solution').count()==1,'unique optimum has one score and includes tail-source inspection')
    page.locator('#difference').select_option('4')
    check('铜廊 03 回声 +2' in page.locator('#explain').inner_text(),'unique optimal score shows a delayed tail even without an alternative')
    ctx.close()
    mobile=chromium.new_context(viewport={'width':390,'height':844}, device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce',locale='zh-CN')
    mobile.route("**/*",only_local)
    page=mobile.new_page()
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(url);cell(page,0,0).tap();page.locator('#mute').tap()
    page.locator('#hint').tap()
    check('第 3 拍' in page.locator('#message').inner_text() and page.locator('#mute').inner_text()=='已静音','touch, mute and hint work at 390px with reduced motion')
    check(page.evaluate('document.documentElement.scrollWidth === innerWidth'),'390px viewport has no horizontal overflow')
    page.evaluate('scrollTo(0,0)');capture(page,'mobile');capture(page,'mobile-full',True)
    cell(page,2,1).tap()
    check('最省 2 击' in page.locator('#message').inner_text(),'touch-only play completes a level')
    page.set_viewport_size({'width':320,'height':700})
    check(page.evaluate('document.documentElement.scrollWidth === innerWidth'),'320px viewport has no horizontal overflow')
    sources(page,4)
    page.locator('#origins button').tap()
    check(cell(page,2,1).evaluate("e=>e===document.activeElement && e.classList.contains('traced')") and page.locator('.number.selected').get_attribute('data-beat')=='4','tail-to-origin touch jump preserves tail selection across mobile grid groups')
    capture(page,'source-jump-mobile')
    page.locator('#return-beat').tap()
    page.locator('#level').select_option('1')
    page.locator('#compare').tap()
    check(page.locator('#analysis').evaluate('e=>e.scrollWidth<=e.clientWidth'),'320px optimal comparison fits dialog')
    page.locator('#difference').select_option('3')
    page.set_viewport_size({'width':390,'height':844})
    capture(page,'alternate-mobile')
    mobile.close(); chromium.close()
server.shutdown()
check(not errors,'no browser exceptions')
record={'chromium':chromium.version,'checks':notes,'browserErrors':errors,'desktop':[1366,900],'touch':[390,844],'origins':'127.0.0.1 static server; all external requests blocked','measurements':audio_measurements,'audio':'real AudioContext graph, analyser peak > 0.001; emitted oscillator count by mode'}
(out/'v3-browser.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(record,ensure_ascii=False,indent=2))
