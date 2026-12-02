"""Run with Python, Playwright and system Chromium. Serves one synthetic HTML page on loopback."""
import asyncio
import http.server
import shutil
import subprocess
import threading

from playwright.async_api import async_playwright

class TestPage(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        content=b'<!doctype html><meta charset=utf-8><title>Synthetic counter</title>'
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Content-Length',str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self,*args):
        pass

js="""async (name) => {
 window.tag=name; window.ev=[]; window.errs=[];
 window.addEventListener('storage',e=>{if(e.key==='counter') ev.push([e.oldValue,e.newValue,localStorage.getItem('counter')]);});
 const db=await new Promise((res,rej)=>{const q=indexedDB.open('counter-v1',1); q.onupgradeneeded=()=>q.result.createObjectStore('counter'); q.onsuccess=()=>res(q.result); q.onerror=()=>rej(q.error); });
 window.dbop=(key,fn)=>new Promise((res,rej)=>{const t=db.transaction('counter','readwrite');const st=t.objectStore('counter');const q=st.get(key);let out;t.oncomplete=()=>res(out);t.onabort=()=>rej(t.error);q.onsuccess=()=>{const old=q.result??0; const next=fn(old);out=[old,next]; if(next!==null)st.put(next,key);};});
 window.inc=async(kind,n)=>{const hist=[];for(let i=0;i<n;i++){
  if(kind==='idb'){hist.push(await dbop('counter',old=>old+1));continue;}
  hist.push(await navigator.locks.request('sync-counter',()=>{const old=Number(localStorage.getItem('counter')||0);const next=old+1;localStorage.setItem('counter',String(next));return [old,next];}));
 }return hist;};
 window.prepare=(kind,i)=>{const key=kind+'-r'+i;window.pendingKey=key;window.r=navigator.locks.request('turn',async()=>{
  if(kind==='idb')return await dbop(key,old=>old===0?tag:null);
  const old=localStorage.getItem(key);if(old===null)localStorage.setItem(key,tag);return [old,old===null?tag:null];
 });return true;};
 window.hold=()=>new Promise(res=>{window.held=navigator.locks.request('turn',()=>new Promise(release=>{window.go=release;res(true);}));});
 return [navigator.userAgent,window.crossOriginIsolated];
}"""
async def main():
    httpd=http.server.ThreadingHTTPServer(('127.0.0.1',0),TestPage)
    threading.Thread(target=httpd.serve_forever,daemon=True).start()
    executable=shutil.which('chromium') or shutil.which('google-chrome')
    assert executable, 'Install Chromium or Google Chrome'
    async with async_playwright() as pw:
        br=await pw.chromium.launch(executable_path=executable,headless=True,args=['--no-sandbox'])
        ctx=await br.new_context(); pages=await asyncio.gather(*[ctx.new_page() for i in range(3)])
        base='http://127.0.0.1:'+str(httpd.server_address[1])+'/index.html'
        await asyncio.gather(*[p.goto(base+'?'+tag) for p,tag in zip(pages,'ABQ')])
        env=await asyncio.gather(*[p.evaluate(js,tag) for p,tag in zip(pages,'ABQ')])
        print('Environment',subprocess.check_output([executable,'--version'],text=True).strip(),env[0],flush=True)
        cdp=await br.new_browser_cdp_session()
        print('renderer process IDs',[p['id'] for p in (await cdp.send('SystemInfo.getProcessInfo'))['processInfo'] if p['type']=='renderer'],flush=True)
        a,b,q=pages
        report={}
        for kind in ['local','idb']:
            reads=await asyncio.gather(*(p.evaluate('([kind,n])=>inc(kind,n)',[kind,400]) for p in (a,b)))
            seen=sorted(i[0] for log in reads for i in log);doubles=sum(x==y for x,y in zip(seen,seen[1:]))
            if kind=='local':state=await asyncio.gather(*(p.evaluate("Number(localStorage.counter)") for p in pages))
            else:state=await q.evaluate("dbop('counter',()=>null)")
            report[kind]={'counts':[len(v) for v in reads],'duplicates':doubles,'highest_before':max(seen),'final':state,
                          'first_duplicate_examples':[x for x,y in zip(seen,seen[1:]) if x==y][:12]}
            print('increment',kind,report[kind],flush=True)
        for kind in ['local','idb']:
            double=[]; accepted=[0,0]; allruns=[]
            for i in range(100):
                await q.evaluate('hold()')
                # Preload each renderer cache before queueing, mirroring two live tabs.
                await asyncio.gather(*(p.evaluate("k=>localStorage.getItem(k)",kind+'-r'+str(i)) for p in (a,b)))
                await a.evaluate('([k,i])=>prepare(k,i)',[kind,i])
                await q.evaluate("""async()=>{while(!(await navigator.locks.query()).pending.some(x=>x.name==='turn')){}}""")
                await b.evaluate('([k,i])=>prepare(k,i)',[kind,i])
                await q.evaluate("""async()=>{for(;;){let ls=await navigator.locks.query();if(ls.pending.filter(x=>x.name==='turn').length===2){go();await held;return 2;}}}""")
                results=await asyncio.gather(*(p.evaluate('r') for p in (a,b)))
                won=[v[1] is not None for v in results];accepted=[x+y for x,y in zip(accepted,won)]
                if won==[True,True]:double.append((i,results))
                allruns.append(results)
            report['cas_'+kind]={'rounds':len(allruns),'accepts':accepted,'double':len(double),'examples':double[:5]}
            print('CAS',kind,report['cas_'+kind],flush=True)
        events=await asyncio.gather(*(p.evaluate('ev') for p in pages))
        for i,evs in enumerate(events):
            mismatch=[row for row in evs if row[1]!=row[2]]
            print('storage event historic payload vs current storage',i,len(mismatch),'/',len(evs),'examples',mismatch[:4])
        # A second CAS uses only an IndexedDB readwrite transaction, with no Web Locks.
        winners={}; double=0
        for i in range(100):
            key='native-cas-'+str(i)
            rows=await asyncio.gather(*(page.evaluate("k=>dbop(k,old=>old===0?tag:null)",key) for page in (a,b)))
            successful=[row[1] for row in rows if row[1] is not None]
            double+=int(len(successful)==2)
            assert len(successful)==1, (i,rows)
            winners[key]=successful[0]
        fresh=await ctx.new_page()
        await fresh.goto(base+'?fresh')
        await fresh.evaluate(js,'fresh')
        observed=await fresh.evaluate("async keys=>Promise.all(keys.map(async k=>(await dbop(k,()=>null))[0]))",list(winners))
        assert observed==list(winners.values())
        print('IDB only, simultaneous CAS without Web Locks: 100 rounds,',
              'A won',list(winners.values()).count('A'),'B won',list(winners.values()).count('B'),
              'double winners',double,'new same-origin page matched all 100 winners')
        assert report['idb']['duplicates']==0 and report['idb']['final'][0]==800
        assert report['cas_idb']['double']==0
        print('Verified IndexedDB increment, ordered CAS, simultaneous CAS and reread.')
        await br.close()
    httpd.shutdown()
    httpd.server_close()
asyncio.run(main())
