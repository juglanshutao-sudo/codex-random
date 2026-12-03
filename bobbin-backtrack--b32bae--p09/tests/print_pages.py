"""Validate the physical order of every step in the actual short and long A4 PDFs."""
import json, re, shutil, tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import fitz
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
out = ROOT/'evidence'

def inspect(path, expected_steps, undo=True, overview=False):
    pages=[]
    thumbs=[]
    with fitz.open(path) as doc:
        for n, page in enumerate(doc, 1):
            raw=page.get_text()
            steps=[int(v) for v in re.findall(r'步\s*(\d+)\s+[CT](?=\s|$)',raw)]
            assert steps and ('步前线序' if undo else '步后线序') in raw and '段末线序' in raw,(n,raw)
            assert ('起线' in raw or '段首线序' in raw) and '页' in raw,(n,raw)
            pix=page.get_pixmap(matrix=fitz.Matrix(.64,.64),alpha=False)
            thumb=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
            dark=sum(thumb.convert('L').histogram()[:160])
            assert dark>1500,(n,dark)
            pages.append({'page':n,'steps':steps,'textChars':len(raw),'darkPixelsAt64pct':dark})
            thumbs.append(thumb)
    assert [s for page in pages for s in page['steps']]==(list(range(expected_steps,0,-1)) if undo else list(range(1,expected_steps+1))),pages
    if overview:
        w,h=thumbs[0].size
        overview=Image.new('RGB',(w*4,h*((len(thumbs)+3)//4)), '#bbb')
        for n,im in enumerate(thumbs): overview.paste(im,((n%4)*w,(n//4)*h))
        overview.save(out/'long64-pages.png')
    return pages

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(('127.0.0.1',48109),partial(SimpleHTTPRequestHandler,directory=ROOT)) as server,sync_playwright() as driver:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=driver.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
        p=browser.new_page(viewport={'width':1280,'height':900})
        p.goto('http://127.0.0.1:48109/',wait_until='load')
        p.locator('#file').set_input_files(ROOT/'examples/long64.json')
        p.locator('#inspectOnly').wait_for()
        p.pdf(path=Path(tmp)/'plan.pdf',format='A4',print_background=True,prefer_css_page_size=True)
        plan_pages=inspect(Path(tmp)/'plan.pdf',64,False)
        p.locator('#inspectOnly').click()
        p.pdf(path=out/'long64.pdf',format='A4',print_background=True,prefer_css_page_size=True)
        p.locator('#library').click();p.locator('[data-sample=double]').click()
        p.locator('#checkNext').click();p.locator('#value').select_option('B');p.locator('#commitCheck').click()
        p.locator('#inspectOnly').click()
        p.pdf(path=out/'reverse-card.pdf',format='A4',print_background=True,prefer_css_page_size=True)
        # Maximal slots and long user labels exercise wrapped rows and dense evidence.
        stress=p.evaluate('''() => {
          const c={...Samples.double,title:'密集观测'.repeat(16),colors:Array(12).fill('亚麻'),
            pins:[12,12,8].map((n,i)=>({name:'针'.repeat(29)+i,start:1+i*4,ops:'CT'.repeat(n)})),
            confirmed:0,checks:[],observations:[]};
          const plan=Lace.flatten(c),h=Lace.history(c,plan,1);
          for(let i=0;i<plan.length;i++)for(const mode of Lace.modes){
            const n=['id','color'].includes(mode)?12:(plan[i].op==='C'?1:2);
            for(let slot=1;slot<=n;slot++){
              const q={step:i+1,mode,slot};c.observations.push({...q,value:Lace.observe(c,h,q)});
            }
          }
          return c;
        }''')
        p.locator('#file').set_input_files({'name':'dense.json','mimeType':'application/json',
            'buffer':json.dumps(stress,ensure_ascii=False).encode()})
        p.wait_for_function("document.querySelector('#caseName').textContent.startsWith('密集观测')")
        p.locator('#inspectOnly').click()
        p.pdf(path=Path(tmp)/'dense.pdf',format='A4',print_background=True,prefer_css_page_size=True)
        dense_pages=inspect(Path(tmp)/'dense.pdf',64)
        browser.close()
    results={'planOnlyPages':len(plan_pages),'dense12Bobbin':{'pages':len(dense_pages),'observations':len(stress['observations']),'coveredSteps':64},'long':inspect(out/'long64.pdf',64,overview=True),'short':inspect(out/'reverse-card.pdf',5)}
    assert len(results['short'])==1
    print(json.dumps(results,indent=2))
