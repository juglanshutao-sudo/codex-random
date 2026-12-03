"""Independent equal-score fixture, compatibility, and pulse count of actually played audio buffers."""
import json,sys
from pathlib import Path
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve();dest=Path(__file__).parent;ns='{http://www.w3.org/2000/svg}'
truth=[0,0,0,1,0];guesses=[[0,0,0,0,0],[0,0,0,1,1]]
def errors(truth,guess):
    return [[i,j] for i in range(5) for j in range(i+1,5) if (truth[i]==truth[j])!=(guess[i]==guess[j])]
expected=[dict(truth=truth,guess=g,errors=errors(truth,g),score=6) for g in guesses]
legacy=dict(truth=[4,3,1,0,2],score=7)
rows=[dict(id='old',date='2000-01-01',rounds=[legacy]*3),dict(id='new',date='2000-01-02',rounds=[*expected,expected[0]])]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    ctx=b.new_context(viewport=dict(width=320,height=740),has_touch=True,is_mobile=True)
    ctx.route('http://localhost/**',lambda r:r.fulfill(path=root/(r.request.url.split('localhost/',1)[1] or 'index.html')))
    # Count strong onsets of 10-ms RMS windows independently of the game's own waveform matching.
    ctx.add_init_script("""window.onsets=[];const old=AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start=function(...args){
        const x=this.buffer.getChannelData(0), k=Math.round(this.buffer.sampleRate*.01), energies=[];
        for(let i=0;i+k<=x.length;i+=k){let e=0;for(let j=0;j<k;j++)e+=x[i+j]**2;energies.push(Math.sqrt(e/k));}
        const top=Math.max(...energies);let peaks=0,armed=true;
        for(const e of energies){if(armed&&e>top*.50){peaks++;armed=false;}if(e<top*.24)armed=true;}
        onsets.push(peaks);return old.apply(this,args)}""")
    tab=ctx.new_page(); tab.goto('http://localhost');tab.evaluate("(v)=>localStorage.setItem('fiveIncenses.gallery.v1',JSON.stringify(v))",rows)
    tab.reload();tab.locator('#toShelf').tap()
    for idx,name in [(0,'equal'),(1,'legacy')]:
        with tab.expect_download() as dl:tab.locator('.exportFold').nth(idx).tap()
        out=dest/f'final-{name}.svg';dl.value.save_as(out);tree=ET.parse(out)
        items=json.loads(tree.findtext('.//'+ns+'metadata'))['rounds'];lines=[e.text for e in tree.iter(ns+'text') if e.text]
        if idx==0:
            assert items[:2]==expected and all(any(text.startswith('作答') and text.endswith(s) for text in lines) for s in ['甲 甲 甲 甲 甲','甲 甲 甲 乙 乙'])
        else:
            assert items==[legacy]*3 and sum('旧藏' in line for line in lines)==3
        print(name,'scores',[entry['score'] for entry in items],'errors',[entry.get('errors') for entry in items],flush=True)
    tab.locator('.openFold').last.tap();assert not tab.locator('.train').count()
    tab.locator('.listenOriginal').tap();tab.wait_for_function("document.querySelector('.readerCue').textContent==='听毕'")
    counts=tab.evaluate('onsets');print('legacy actual AudioBuffer pulse counts',counts,'expected',[i+1 for i in legacy['truth']],flush=True)
    assert counts==[i+1 for i in legacy['truth']]
    tab.locator('.closeReader').tap();tab.locator('.openFold').first.tap()
    first=tab.locator('.studyRecord').inner_text();tab.locator('.roundTabs button').nth(1).tap();second=tab.locator('.studyRecord').inner_text()
    assert first!=second and '1–4' in first and '1–5' in second
    print('open fold alternative guesses survived with visibly distinct original wrong pairs')
    tab.locator('.closeReader').tap();tab.locator('#toGame').tap();assert '0/5' in tab.locator('#progress').inner_text()
    b.close()
