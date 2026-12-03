"""Run the interactive exhibition as a real visitor, verify export and re-opened PNGs."""
import argparse, base64, contextlib, functools, hashlib, io, json, math, os, shutil, threading
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from PIL import Image
from PIL import ImageChops
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
def inspect(img):
    return np.asarray(img.convert('L'),dtype=float)
def rms(a):return float(np.sqrt(np.mean(a*a)))
def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('--evidence',type=Path)
    args=arg.parse_args()
    with contextlib.ExitStack() as stack:
        temp=Path(stack.enter_context(TemporaryDirectory()))
        out=args.evidence or temp
        out.mkdir(parents=True,exist_ok=True)
        server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        stack.callback(server.server_close);stack.callback(server.shutdown)
        pw=stack.enter_context(sync_playwright())
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox']);stack.callback(browser.close)
        ctx=browser.new_context(viewport={'width':1280,'height':900},device_scale_factor=1)
        page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/');page.wait_for_function("document.querySelectorAll('.thumb[src]').length===3")
        # Constant-field invariance, invalid parameter and channel size defense.
        assert page.evaluate("""()=>{const a=Float32Array.from({length:63},()=>.4), b=PrintEngine.blur(a,9,7,4);
        if(!b.every(v=>Math.abs(v-.4)<1e-6))return false;
        for(const bad of [0,-1,NaN,Infinity,31]){let threw=false;try{PrintEngine.blur(a,9,7,bad)}catch(e){threw=true}if(!threw)return false}
        try{PrintEngine.blur(a,4,3,2);return false}catch(e){} return true;}""")
        captures=[]; rows=[]
        for i in range(3):
            page.locator('.plate').nth(i).click();page.wait_for_function(f"document.querySelector('#plate').dataset.params==='{i}/5/2'")
            big=page.locator('#plate').bounding_box()
            with page.expect_download() as dl:page.locator('#download').click()
            fullpath=temp/f'full-{i}.png';dl.value.save_as(fullpath)
            if i==0:page.screenshot(path=out/'desktop.png')
            page.locator('#far').click()
            small=page.locator('#plate').bounding_box()
            assert 0.075<small['width']/big['width']<0.085
            with page.expect_download() as dl:page.locator('#download').click()
            tiny_export=temp/f'far-{i}.png';dl.value.save_as(tiny_export)
            assert tiny_export.read_bytes()==fullpath.read_bytes()
            image=Image.open(fullpath);assert image.size==(640,480)
            tiny=Image.open(io.BytesIO(page.locator('#plate').screenshot())).convert('RGB')
            # Independent area-integration reference, including fractional edge pixels.
            def weights(old,new):
                lo=np.arange(new)[:,None]*old/new
                hi=(np.arange(new)[:,None]+1)*old/new
                xs=np.arange(old)[None,:]
                return np.maximum(0,np.minimum(hi,xs+1)-np.maximum(lo,xs))/(old/new)
            payload=page.locator('#plate').evaluate("c=>c.toDataURL().split(',')[1]")
            surface=np.asarray(Image.open(io.BytesIO(base64.b64decode(payload))).convert('RGB'),dtype=float)
            th,tw=surface.shape[:2]
            ax,ay=weights(640,tw),weights(480,th)
            rgb=np.asarray(image.convert('RGB'),dtype=float)
            area_error=max(float(np.max(np.abs(ay@rgb[:,:,c]@ax.T-surface[:,:,c]))) for c in range(3))
            assert area_error<=.501
            captures.append((image.copy(),tiny.copy()))
            if i==0:page.screenshot(path=out/'far.png')
            page.locator('#scale').focus();page.keyboard.press('ArrowRight');assert page.locator('#scale').input_value()=='9'
            page.locator('summary').focus();page.keyboard.press('Enter');assert page.locator('#proof').evaluate('el=>el.open')
            # Derive separation from authoritative source luminances at the actual thumbnail scale.
            data=page.evaluate("""async(w)=>{const p=plates[selected],a=await pixels(p.far),b=await pixels(p.near);
            const low=PrintEngine.blur(a,640,480,p.l),sm=PrintEngine.blur(b,640,480,p.h);
            const detail=b.map((x,i)=>.62*(x-sm[i]));const h=Math.round(w*.75);
            let sqFull=0,sqTiny=0;for(const x of detail)sqFull+=x*x;
            for(let y=0;y<h;y++)for(let x=0;x<w;x++){let sum=0,n=0;for(let j=Math.floor(y*480/h);j<Math.floor((y+1)*480/h);j++)for(let i=Math.floor(x*640/w);i<Math.floor((x+1)*640/w);i++){sum+=detail[j*640+i];n++}sqTiny+=(sum/n)**2}
            return {native:Math.sqrt(sqFull/detail.length),small:Math.sqrt(sqTiny/(w*h)),clipped:(await original(selected)).clipped/detail.length};}""",round(small['width']))
            assert data['small']<data['native']*.2 and data['clipped']<.003
            page.locator('#sigmaH').focus();page.keyboard.press('ArrowRight');page.wait_for_function(f"document.querySelector('#plate').dataset.params==='{i}/5/2.5'")
            assert '自调校样' in page.locator('#edition').inner_text()
            if i==0:
                page.reload();page.wait_for_function("document.querySelector('#plate').dataset.params==='0/5/2.5'")
                assert 'H2.5' in page.locator('#edition').inner_text()
                page.locator('summary').click()
            with page.expect_download() as dl:page.locator('#download').click()
            changed=temp/f'changed-{i}.png';dl.value.save_as(changed)
            assert ImageChops.difference(Image.open(changed).convert('RGB'),image.convert('RGB')).getbbox()
            page.locator('#reset').click();page.wait_for_function(f"document.querySelector('#plate').dataset.params==='{i}/5/2'")
            assert '原版' in page.locator('#edition').inner_text()
            if i==1:page.locator('#proof').screenshot(path=out/'proof.png')
            rows.append(dict(plate=i+1,near_width=big['width'],far_width=small['width'],max_area_sample_error=area_error,png_sha256=hashlib.sha256(fullpath.read_bytes()).hexdigest(),**data))
        for i,(img,tiny) in enumerate(captures):
            img.save(out/f'print-{i+1}.png');tiny.save(out/f'actual-far-{i+1}.png')
        page.set_viewport_size({'width':375,'height':812});page.locator('.plate').nth(0).click()
        page.wait_for_function("document.querySelector('#plate').dataset.params==='0/5/2'")
        page.screenshot(path=out/'mobile.png',full_page=True)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.locator('#far').click();mobileFar=page.locator('#plate').bounding_box()['width']
        page.set_viewport_size({'width':320,'height':660});page.locator('summary').click()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        # Cross-context reopen: the parameter file carries art, both filters and scale.
        page.locator('#sigmaL').fill('8');page.locator('#sigmaL').dispatch_event('input')
        page.locator('#sigmaH').fill('3');page.locator('#sigmaH').dispatch_event('input')
        page.wait_for_function("document.querySelector('#plate').dataset.params==='0/8/3'")
        with page.expect_download() as dl:page.click('#saveRecipe')
        recipe=temp/'proof.json';dl.value.save_as(recipe)
        data=json.loads(recipe.read_text());assert data['low']==8 and data['high']==3 and data['scale']==8
        with page.expect_download() as dl:page.click('#download')
        before=temp/'custom-before.png';dl.value.save_as(before)
        fresh=browser.new_context(viewport={'width':320,'height':680})
        other=fresh.new_page();other.goto(page.url);other.wait_for_selector('.thumb[src]')
        other.locator('#recipeFile').set_input_files(recipe)
        other.wait_for_function("document.querySelector('#plate').dataset.params==='0/8/3' && document.querySelector('#scale').value==='8'")
        assert '自调校样' in other.locator('#edition').inner_text()
        with other.expect_download() as dl:other.click('#download')
        after=temp/'custom-after.png';dl.value.save_as(after)
        assert before.read_bytes()==after.read_bytes()
        other.locator('#recipeFile').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
        other.wait_for_function("document.querySelector('#status').innerText.includes('未打开')")
        assert other.locator('#plate').get_attribute('data-params')=='0/8/3'
        for kind,observer in [('mobile',other),('desktop',page)]:
            captured=False
            if kind=='desktop': observer.set_viewport_size({'width':1280,'height':900})
            observer.click('#startReading')
            sizes=[]
            for idx in range(9):
                observer.wait_for_function("!document.querySelector('#answerNext').disabled")
                w=observer.locator('#blindPlate').bounding_box()['width'];sizes.append(w)
                assert w in (36,100,240)
                assert not any(word in observer.locator('#reading').inner_text() for word in ('飞蛾','沙漏','水母','灯泡','游鱼','帆船'))
                if w==100 and not captured:
                    observer.screenshot(path=out/f'blind-{kind}.png')
                    captured=True
                observer.locator('#answer').fill('操作测试 '+str(idx));observer.click('#answerNext')
            with observer.expect_download() as dl:observer.click('#exportReading')
            path=temp/f'{kind}.json';dl.value.save_as(path);answers=json.loads(path.read_text())['answers']
            assert len({(r['plate'],r['width']) for r in answers})==9
            assert all(r['response']=='操作测试 '+str(i) for i,r in enumerate(answers))
            assert observer.evaluate('document.documentElement.scrollWidth<=innerWidth')
            observer.click('#closeReading')
        fresh.close()
        assert not errors,errors
        report=dict(browser=browser.version,plates=rows,mobile_far_width=mobileFar,client_errors=errors,portable_recipe_png_equal=True,blind_sessions=2,blind_records_per_session=9,css_widths=[36,100,240])
        (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
