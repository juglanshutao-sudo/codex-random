"""Exercise seeded puzzles, actual rendered audio and silent replay in Chromium."""
import json, os, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
url=sys.argv[1]
stage=sys.argv[2] if len(sys.argv)>2 else 'v3'
out=Path(__file__).resolve().parents[1]/'evidence'
audio_tap="""
const connect=AudioNode.prototype.connect;
AudioNode.prototype.connect=function(destination,...args) {
  if(destination instanceof AudioDestinationNode) {
    if(!window.meter) { window.meter=this.context.createAnalyser(); meter.fftSize=2048;meter.smoothingTimeConstant=0; }
    connect.call(this,meter);
  }
  return connect.call(this,destination,...args);
};
window.audioProbe=async()=>{
  const frames=[];
  for(let i=0;i<42;i++){
    await new Promise(r=>setTimeout(r,40));
    const beat=document.querySelector('.beat.playing-beat')?.dataset.t;
    const a=new Uint8Array(meter.fftSize),f=new Float32Array(meter.frequencyBinCount);
    meter.getByteTimeDomainData(a);meter.getFloatFrequencyData(f);
    const amp=Math.max(...a.map(v=>Math.abs(v-128)))/128;
    const peak=f.indexOf(Math.max(...f))*meter.context.sampleRate/meter.fftSize;
    frames.push([Number(beat),amp,peak]);
  }
  return frames;
};
"""
def open_seed(page,seed):
    page.locator('#groves').click()
    page.locator('#seed').fill(str(seed))
    page.get_by_role('button',name='Open seed').click()
def answer(page):
    page.locator('#hint').click()
    m=re.search(r'Place (Alder|Birch|Cedar) on beat (\d+)',page.locator('#message').inner_text())
    assert m,page.locator('#message').inner_text()
    name,t=m.groups();page.locator('.bell').nth(['Alder','Birch','Cedar'].index(name)).click()
    page.locator('.slot').nth(int(t)-1).click()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    ctx=browser.new_context(viewport={'width':1280,'height':820},reduced_motion='reduce')
    ctx.add_init_script(audio_tap);page=ctx.new_page();errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(url,wait_until='networkidle')
    page.locator('.slot').first.click()
    page.locator('#sound').click();page.wait_for_timeout(850)
    page.locator('#play').click()
    frames=page.evaluate('audioProbe()')
    def strongest(at):
        return max([r for r in frames if r[0]==at],key=lambda r:r[1])
    c,g=strongest(0),strongest(2)
    assert c[1]>.02 and 225<c[2]<300,(c,frames)
    assert g[1]>.02 and 355<g[2]<430,(g,frames)
    page.wait_for_function("document.querySelector('#play').textContent.includes('Play score')")
    page.locator('#sound').click();page.locator('#play').click()
    quiet=page.evaluate('audioProbe()');assert max(r[1] for r in quiet)<.01,quiet
    open_seed(page,412)
    target=page.locator('.cell').evaluate_all('(nodes)=>nodes.map(n=>n.ariaLabel)')
    assert page.locator('#chapter').inner_text().endswith('000412')
    answer(page);slots=page.locator('.slot').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.bell)')
    page.close();page=ctx.new_page();page.goto(url)
    assert page.locator('.slot').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.bell)')==slots
    assert page.locator('#chapter').inner_text().endswith('000412')
    open_seed(page,8);open_seed(page,412)
    assert page.locator('.slot').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.bell)')==slots
    page.screenshot(path=out/f'{stage}-wild.png')
    for _ in range(10):
        if page.locator('.next').count():break
        answer(page)
    assert 'Seed' in page.locator('#chapter').inner_text().title()
    assert page.locator('.next').inner_text()=='Replay this seed'
    page.locator('.next').click()
    assert page.locator('.cell').evaluate_all('(nodes)=>nodes.map(n=>n.ariaLabel)')==target
    assert page.locator('.slot.has').count()==0
    page.locator('#groves').click();page.locator('[data-level="0"]').click()
    assert page.locator('.slot').first.get_attribute('data-bell')=='0'
    page.locator('#groves').click()
    assert page.locator('[data-level]:disabled').count()==5
    page.locator('#seed').fill('000000');page.locator('#wild-form [type="submit"]').click()
    assert page.locator('#seed-error').inner_text()
    page.locator('#new-seed').click()
    assert re.match(r'WILD GROVE / SEED \d{6}',page.locator('#chapter').inner_text())
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
    mobile.goto(url);open_seed(mobile,2)
    assert mobile.locator('.slot').count()==9 or mobile.locator('.slot').count()==10
    mobile.locator('.bell').nth(1).tap();mobile.locator('.slot').first.tap()
    assert mobile.locator('.slot').first.get_attribute('data-bell')=='1'
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    mobile.screenshot(path=out/f'{stage}-wild-mobile.png')
    print(json.dumps({'chromium':browser.version,'audio':{'directPeakHz':round(c[2],2),'echoPeakHz':round(g[2],2),'directPeakAmplitude':c[1],'echoPeakAmplitude':g[1],'mutedMaxAmplitude':max(r[1] for r in quiet)},'verified':['seeded exact hints','close and reopen seeded draft','solved replay restores original target','separate per-seed drafts','campaign draft isolation','validation and random challenge','mobile seeded schedule and no page overflow']},indent=2))
    assert not errors,errors
    browser.close()
