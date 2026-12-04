"""Pinned independent Chromium digital-only checks, no person or device inference."""
import base64,csv,hashlib,json,os,re,subprocess,sys,tempfile,urllib.request,math
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from playwright.sync_api import expect,sync_playwright

HTML=b'''<!doctype html><meta charset="utf-8"><style>body{margin:0}video{width:100%;height:auto}</style>
<video controls preload="metadata" playsinline src="/film/three-nods.mp4"></video>
<video controls preload="metadata" playsinline src="/film/three-cuts.mp4"></video>'''
@contextmanager
def serve(src,portrait,traffic):
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*a,**kw): super().__init__(*a,directory=str(src),**kw)
        def log_message(self,*_): pass
        def do_GET(self):
            if not portrait:return super().do_GET()
            path=urlsplit(self.path).path
            if path=='/':
                self.send_response(200); self.send_header('Content-Type','text/html'); self.send_header('Content-Length',str(len(HTML))); self.end_headers(); self.wfile.write(HTML); return
            if path not in ('/film/three-cuts.mp4','/film/three-nods.mp4'):return self.send_error(404)
            content=(src/path.lstrip('/')).read_bytes()
            n=len(content); header=self.headers.get('Range'); first=0; last=n-1; status=200
            if header:
                match=re.fullmatch(r'bytes=(\d+)-(\d*)',header)
                if not match:return self.send_error(416)
                first=int(match.group(1)); last=min(n-1,int(match.group(2))) if match.group(2) else n-1
                if not 0<=first<=last:return self.send_error(416)
                status=206
            traffic.append([path,header,status,first,last,self.headers.get('User-Agent','')[:150]])
            self.send_response(status); self.send_header('Content-Type','video/mp4'); self.send_header('Accept-Ranges','bytes')
            self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(last-first+1))
            if status==206:self.send_header('Content-Range',f'bytes {first}-{last}/{n}')
            self.end_headers()
            try:self.wfile.write(content[first:last+1])
            except (BrokenPipeError,ConnectionResetError):pass
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:yield f'http://127.0.0.1:{server.server_port}/'
        finally: server.shutdown()

def args():
    out={'args':['--disable-background-networking','--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']}
    if os.getenv('CHROMIUM'):out['executable_path']=os.environ['CHROMIUM']
    return out

def restricted(context,url,errors):
    context.set_default_timeout(8000)
    def route(r):
        if r.request.url.startswith(url):r.continue_()
        else:errors.append('non-loopback request held: '+r.request.url);r.abort()
    context.route('**/*',route)

def new_page(context,url,errors):
    p=context.new_page(); p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(url,wait_until='domcontentloaded'); return p

def native_refs(file,frames):
    w,h=160,90
    unique=sorted(set(frames)); filters="+".join(f'eq(n\\,{i})' for i in unique)
    raw=subprocess.check_output(['ffmpeg','-v','error','-threads','1','-filter_threads','1','-i',str(file),'-map','0:v:0','-an','-vf',
        f'select={filters},scale={w}:{h}:flags=area','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'])
    unit=w*h*3
    assert len(raw)==unit*len(unique),(file,len(raw),unique)
    return {n:raw[i*unit:(i+1)*unit] for i,n in enumerate(unique)}

def portrait(pw,src,out,report):
    names=['three-nods.mp4','three-cuts.mp4']
    hashes=['d61735e81306c0b7c627e31f5d42a82594e34825b59cc1bd8bdcdd6b8b4b4615','e27c17ea08f03488714dd9f041fbd8037ff8b1b316f598d827b9a0bb9baa3d62']
    shape=[(800,450,620),(976,216,232)]
    schedule=[[404,31,532,128,610,270],[150,0,64,193,95,231]]
    expected=[]
    for name,sha,frames in zip(names,hashes,schedule,strict=True):
        f=src/'film'/name; assert hashlib.sha256(f.read_bytes()).hexdigest()==sha
        expected.append(native_refs(f,frames))
    with (src/'film/compare-map.csv').open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==232 and list(rows[64].values())==['64','128','264','404']
    assert list(rows[0].values())==['0','64','',''] and not rows[231]['first_source_frame'] and not rows[231]['second_source_frame'] and rows[231]['third_source_frame']
    traffic=[]
    with serve(src,True,traffic) as url:
        for name in names:
            rq=urllib.request.Request(url+'film/'+name,headers={'Range':'bytes=190-249','User-Agent':'QA-range-control'})
            with urllib.request.urlopen(rq,timeout=5) as response:
                data=response.read()
                assert response.status==206 and data==(src/'film'/name).read_bytes()[190:250]
        browser=pw.chromium.launch(**args());report['browser']=browser.version
        ctx=browser.new_context(viewport={'width':390,'height':730},accept_downloads=False,service_workers='block')
        restricted(ctx,url,report['faults']); page=new_page(ctx,url,report['faults'])
        report['media']={}
        for i,(name,sh,frames,ref) in enumerate(zip(names,shape,schedule,expected,strict=True)):
            v=page.locator('video').nth(i)
            v.scroll_into_view_if_needed()
            v.evaluate('''v=>new Promise((res,rej)=>{if(v.readyState>=1)return res(); if(v.error)return rej(Error(v.error.message)); v.addEventListener('loadedmetadata',res,{once:true});v.addEventListener('error',()=>rej(Error(v.error.message)),{once:true});setTimeout(()=>rej(Error('metadata timeout')),5000)})''')
            meta=v.evaluate('v=>[v.videoWidth,v.videoHeight,v.duration,v.controls,v.paused]')
            assert meta==[sh[0],sh[1],sh[2]/16,True,True],meta
            witnesses=[]
            for n in frames:
                # At its final presentation frame Chromium can mark a paused seek
                # ended. Assert the native pixel/time there, and test end by actual play separately.
                is_final_frame=n==sh[2]-1
                t=(n+0.30)/16
                result=v.evaluate('''(v,t)=>new Promise((resolve,reject)=>{
                  let done=()=>{try {
                    let c=document.createElement('canvas');c.width=160;c.height=90;let x=c.getContext('2d');
                    x.imageSmoothingQuality='high';x.drawImage(v,0,0,160,90);
                    let bytes=x.getImageData(0,0,160,90).data;
                    let rgb='';for(let i=0;i<bytes.length;i+=4)rgb+=String.fromCharCode(bytes[i],bytes[i+1],bytes[i+2]);
                    resolve({t:v.currentTime,paused:v.paused,ended:v.ended,ready:v.readyState,rgb:btoa(rgb)});
                  } catch(e){reject(e)} };
                  v.addEventListener('seeked',done,{once:true});v.currentTime=t;
                  setTimeout(()=>reject(Error('native seek timeout '+t)),7000);})''',t)
                img=base64.b64decode(result.pop('rgb')); direct=ref[n]
                assert len(img)==len(direct) and result['ready']>=2 and result['paused'],result
                assert is_final_frame or not result['ended'],result
                assert abs(t-result['t'])<=0.016,result
                delta=sum(abs(a-b) for a,b in zip(img,direct,strict=True))/len(img)
                assert delta<=10,(name,n,delta)
                witnesses.append({'frame':n,'seconds':result['t'],'mean_rgb_abs_error':round(delta,4),'canvas_sha256':hashlib.sha256(img).hexdigest()})
            assert len(set(w['canvas_sha256'] for w in witnesses))>=4,witnesses
            # Genuine play / natural end check at the tail; no audio sink or human claim.
            report['media'][name]={'duration':meta[2],'native_seek_ffmpeg_compare':witnesses,'native_tail_ended':False}
            tail=v.evaluate("""v=>new Promise((resolve,reject)=>{
                const goal=v.duration-1.3;
                v.addEventListener('seeked',()=>resolve(v.currentTime),{once:true});
                v.currentTime=goal;
                setTimeout(()=>reject(Error('tail seek timeout')),5000);
            })""")
            assert abs(tail-(meta[2]-1.3))<0.02,tail
            v.evaluate('v=>{v.muted=true;return v.play()}')
            page.wait_for_function('i=>document.querySelectorAll("video")[i].ended',arg=i,timeout=8000)
            fin=v.evaluate('v=>({time:v.currentTime,clean:v.error===null && v.paused && v.ended})')
            assert fin['clean'] and fin['time']-tail>1.2,fin
            v.screenshot(path=out/(name+'.png'))
            report['media'][name].update(native_tail_ended=True, tail_start_seconds=tail,tail_end_seconds=fin['time'])
        ctx.close();browser.close()
    for name in names:
        hits=[r for r in traffic if r[0]=='/film/'+name and 'HeadlessChrome' in r[-1]]
        assert len(hits)>=1 and any(r[2]==206 for r in hits),hits
    report['http_range']=traffic
    report['comparison_map_witnesses']={str(i):list(rows[i].values()) for i in (0,64,231)}
    report['scope']='passive exact shipped media in a minimal native browser harness; not a shipped custom player, audio sink, narrative understanding, or physical phone'

def fold(pw,src,out,report):
    fixture=json.loads((src/'examples/mercer-lane.fold.json').read_text())
    with serve(src,False,[]) as url,tempfile.TemporaryDirectory(prefix='fold-project-') as profile:
        def launch():
            c=pw.chromium.launch_persistent_context(profile,**args(),viewport={'width':390,'height':790},accept_downloads=True,service_workers='block')
            restricted(c,url,report['faults'])
            return c
        c=launch()
        try:
            p=new_page(c,url,report['faults']);report['browser']=p.evaluate('navigator.userAgent')
            row=p.locator('#rows [data-select="atelier"]')
            other=p.locator('#rows [data-select="glass"]')
            choose=lambda locator:locator.press('Enter')
            field=lambda k:p.locator('input[name="'+k+'"]')
            expect(row).to_have_attribute('aria-pressed','true')
            field('x').fill('120')  # overlapping the garden [124,172]
            choose(other)
            expect(row).to_have_attribute('aria-pressed','true')
            expect(other).to_have_attribute('aria-pressed','false')
            expect(p.locator('#message')).to_contain_text('Leave 3 mm')
            expect(field('x')).to_have_value('120')
            choose(p.locator('#sheetTab'))
            expect(p.locator('#modelTab')).to_have_attribute('aria-pressed','true')
            expect(p.locator('#sheetTab')).to_have_attribute('aria-pressed','false')
            # Save must refuse the same uncommitted invalid edit. No side effect/download.
            downloads=[]
            p.on('download',lambda d:downloads.append(d.suggested_filename))
            choose(p.locator('#save'))
            expect(p.locator('#message')).to_contain_text('Leave 3 mm')
            assert not downloads,downloads
            field('x').fill('78');field('h').fill('64')
            choose(other)  # should atomically accept atelier draft, and transfer keyboard focus
            expect(other).to_have_attribute('aria-pressed','true')
            expect(other).to_be_focused()
            expect(field('h')).to_have_value('47')
            choose(row);expect(field('h')).to_have_value('64')
            choose(p.locator('#sectionTab'))
            # Move out of claimed 125° author smoke test by using keyboard at nonpreset 129°.
            p.locator('#angle').press('End')
            for _ in range(51):p.locator('#angle').press('ArrowLeft')
            expect(p.locator('#degree')).to_have_text('129°')
            expect(p.locator('#measurements')).to_contain_text('-51°')
            with p.expect_download() as save:choose(p.locator('#save'))
            saved=out/'browser-download.fold.json';save.value.save_as(saved)
            actual=json.loads(saved.read_text())
            expected=json.loads(json.dumps(fixture));expected['angle']=129
            next(b for b in expected['buildings'] if b['id']=='atelier')['h']=64
            assert actual==expected,(actual,expected)
            p.screenshot(path=out/'fold-atomic-draft.png',full_page=True)
        finally:c.close()
        c=launch()
        try:
            p=new_page(c,url,report['faults'])
            expect(p.locator('#degree')).to_have_text('129°')
            expect(p.locator('input[name=h]')).to_have_value('64')
            choose(p.locator('#sectionTab'))
            with p.expect_download() as sweep:choose(p.locator('#saveSweep'))
            fn=out/'browser-download-sweep.csv';sweep.value.save_as(fn)
            with fn.open() as f:r=list(csv.DictReader(f))
            assert len(r)==181 and r[129]['mountain_deg']=='-51'
            check={}
            for angle in (0,37,90,129,180):
                e=r[angle]; radians=math.radians(angle)
                # Known hinged-strip geometry y = d + h cos theta, z = h sin theta.
                targets={'ridge_y_mm':19+64*math.cos(radians),'ridge_z_mm':64*math.sin(radians)}
                for name,x in targets.items(): assert abs(float(e[name])-x)<=0.00011,(angle,name,e[name],x)
                check[str(angle)]=targets
            report['browser_workflow']={'invalid_draft_blocks_switch_and_save':True,'valid_draft_commits_on_keyboard_switch_and_moves_focus':True,'profile_restart_exact':True,'stored_json_exact':True,'section_csv_ridge_reference':check}
        finally:c.close()
    report['scope']='browser desktop keyboard/narrow layout + application exports; not the separate standalone print CSS or real cut/fold'

if __name__=='__main__':
    name,dst,proof=sys.argv[1:]
    d=Path(proof);d.mkdir(parents=True,exist_ok=True)
    receipt={'case':name,'pass':False,'faults':[]}
    try:
        with sync_playwright() as p: {'portrait':portrait,'fold':fold}[name](p,Path(dst),d,receipt)
        assert not receipt['faults'],receipt['faults'];receipt['pass']=True
    except Exception as e:
        receipt['error']=str(e) or repr(e);raise
    finally:
        (d/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2))
