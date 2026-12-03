"""Replay existing and legacy folds, export two equal scores, train and check sound."""
import argparse, base64, json, pathlib
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright

parser=argparse.ArgumentParser()
parser.add_argument('--out',default='evidence/v3')
params=parser.parse_args()
root=pathlib.Path(__file__).resolve().parents[1]
out=root/params.out
out.mkdir(parents=True,exist_ok=True)
truth=[0,0,0,1,0]
guesses=[[0,0,0,0,0],[0,0,0,1,1]]
rows=[{'truth':truth,'guess':g,'score':6} for g in guesses]+[{'truth':[4,3,2,1,0],'guess':[0,1,2,3,4],'score':10}]
old={'truth':[4,2,0,3,1],'score':6}
fixture=[{'id':'v1-demo','date':'2026-12-02','rounds':[old]*3},{'id':'v2-demo','date':'2026-12-03','rounds':rows}]
with sync_playwright() as d:
    br=d.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
    ctx=br.new_context(viewport={'width':360,'height':760},is_mobile=True,has_touch=True,device_scale_factor=1)
    ctx.add_init_script((root/'scripts/audio-tap.js').read_text())
    ctx.route('http://localhost/**',lambda route:route.fulfill(path=root/(route.request.url.partition('localhost/')[2] or 'index.html')))
    p=ctx.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto('http://localhost/')
    p.evaluate("(data)=>localStorage.setItem('fiveIncenses.gallery.v1',JSON.stringify(data))",fixture)
    p.reload();p.tap('#toShelf')
    assert p.locator('.shelfItem').count()==2
    with p.expect_download() as event:p.locator('.exportFold').first.tap()
    event.value.save_as(out/'same-score.svg')
    ns='{http://www.w3.org/2000/svg}';saved=json.loads(ET.parse(out/'same-score.svg').getroot().findtext(ns+'metadata'))['rounds']
    assert [x['guess'] for x in saved[:2]]==guesses
    assert saved[0]['score']==saved[1]['score']==6 and saved[0]['errors']!=saved[1]['errors']
    p.locator('.openFold').last.tap()
    assert '旧折帖' in p.locator('.studyContent').inner_text() and not p.locator('.train').count()
    p.tap('.listenOriginal');p.wait_for_function("document.querySelector('.readerCue').textContent==='听毕'")
    heard=p.evaluate("""async()=>{const {samples}=await import('./core.mjs');
      const ctx=new AudioContext();const ref=[0,1,2,3,4].map(id=>voiceSignature(samples(id,ctx.sampleRate)));await ctx.close();
      window.whichTones=()=>playedSignatures.map(s=>ref.indexOf(s));return whichTones();}""")
    assert heard==old['truth'],heard
    p.tap('.closeReader');p.locator('.openFold').first.tap()
    p.tap('.listenOriginal');p.wait_for_function("document.querySelector('.readerCue').textContent==='听毕'")
    assert p.evaluate('whichTones().slice(-5)')==truth
    p.screenshot(path=out/'reopened-mobile.png')
    p.tap('.train')
    assert p.locator('.verdict button').first.is_disabled()
    feedback=[]
    while p.locator('.listenTest').count():
        p.tap('.listenTest')
        p.wait_for_function("!document.querySelector('.verdict button').disabled")
        tones=p.evaluate('whichTones().slice(-2)')
        right=0 if tones[0]==tones[1] else 1
        choice=right if feedback else 1-right
        p.locator('.verdict button').nth(choice).tap()
        feedback.append(p.locator('.studyFeedback').inner_text())
        if len(feedback)==1:p.screenshot(path=out/'practice-mobile.png')
        p.tap('.advance')
    assert len(feedback)==2
    assert '首次答对 1 题' in p.locator('.studyContent').inner_text()
    p.tap('.repeatMisses');p.tap('.studyMode');p.tap('.listenTest')
    p.wait_for_function("!document.querySelector('.verdict button').disabled")
    p.locator('.verdict button').nth(1).tap();p.tap('.advance')
    p.tap('.returnRecord');p.locator('.roundTabs button').nth(2).tap()
    assert '十对全合' in p.locator('.studyContent').inner_text() and not p.locator('.train').count()
    assert p.evaluate('document.documentElement.scrollWidth===innerWidth')
    recording=p.evaluate("""()=>new Promise(resolve=>{recorder.onstop=()=>{const reader=new FileReader();
      reader.onload=()=>resolve(reader.result.split(',')[1]);reader.readAsDataURL(new Blob(chunks,{type:recorder.mimeType}));};
      recorder.stop()})""")
    (out/'reader-playback.webm').write_bytes(base64.b64decode(recording))
    p.tap('.closeReader');p.reload();p.tap('#toShelf');assert p.locator('.shelfItem').count()==2
    p.tap('#toGame');assert '已听 0/5' in p.locator('#progress').inner_text()
    assert not errors,errors
    print(json.dumps({'browser':br.version,'mobile':[360,760],'testedSavedEqualScores':saved[:2],'legacyActualVoiceIds':heard,'currentActualVoiceIds':truth,'completedTrainingFeedback':feedback,'retryOnlyMisses':'1 card','untouchedLiveSeat':True,'pageErrors':errors},ensure_ascii=False,indent=2))
    br.close()
