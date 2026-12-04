"""Independent real Chromium / exact-media QA; no listener or subjective claim."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import unquote,urlsplit
import hashlib
import json
import mimetypes
import os
import re
import shutil
import sys
from playwright.sync_api import expect,sync_playwright

class RangeServer(SimpleHTTPRequestHandler):
    protocol_version="HTTP/1.0"
    def log_message(self,*args): pass
    def do_HEAD(self): self.serve(False)
    def do_GET(self): self.serve(True)
    def serve(self, body):
        path=unquote(urlsplit(self.path).path)
        p=(self.server.src/path.lstrip("/")).resolve()
        if not p.is_relative_to(self.server.src) or not p.is_file():
            self.send_error(404); return
        ident=(self.server.fail_path==path and body and "Range" not in self.headers)
        tamper=ident and not self.server.faulted
        if tamper: self.server.faulted=True
        size=p.stat().st_size
        hdr=self.headers.get("Range")
        start=0;end=size-1;status=200
        if hdr:
            m=re.fullmatch(r"bytes=(\d*)-(\d*)",hdr)
            valid=bool(m and (m[1] or m[2]) and size)
            if valid:
                if m[1]:
                    start=int(m[1]); end=min(size-1,int(m[2])) if m[2] else size-1
                else:
                    start=max(0,size-int(m[2]));end=size-1
                valid=0<=start<=end<size
            if not valid:
                self.send_response(416); self.send_header("Content-Range",f"bytes */{size}")
                self.send_header("Content-Length","0");self.end_headers();return
            status=206
        self.send_response(status)
        self.send_header("Content-Type", {".flac":"audio/flac",".wav":"audio/wav"}.get(p.suffix,mimetypes.guess_type(p.name)[0] or "application/octet-stream"))
        self.send_header("Accept-Ranges","bytes")
        self.send_header("Content-Length",str(end-start+1))
        self.send_header("Cache-Control","no-store")
        if status==206:self.send_header("Content-Range",f"bytes {start}-{end}/{size}")
        self.end_headers()
        self.server.requests.append((path,hdr,status,tamper))
        if not body:return
        try:
            with p.open("rb") as f:
                f.seek(start)
                left=end-start+1
                if tamper:
                    data=bytearray(f.read(left))
                    data[-17]^=0x80
                    self.wfile.write(data);return
                while left:
                    data=f.read(min(left,1<<17));self.wfile.write(data);left-=len(data)
        except (BrokenPipeError, ConnectionResetError): pass

@contextmanager
def server(src):
    with ThreadingHTTPServer(("127.0.0.1",0),RangeServer) as s:
        s.src=src;s.requests=[];s.faulted=False;s.fail_path=None
        Thread(target=s.serve_forever,daemon=True).start()
        try:yield s,f"http://127.0.0.1:{s.server_port}"
        finally:s.shutdown()

def dump(out,f,obj):
    (out/f).write_text(json.dumps(obj,ensure_ascii=False,indent=2))

def export(page):
    with page.expect_download() as result: page.locator("#save").click()
    return json.loads(result.value.path().read_text())

def context(browser,origin,**options):
    ctx=browser.new_context(**options)
    outside=[]
    def route(r):
        if r.request.url.startswith(origin+"/"):
            r.continue_()
        else:
            outside.append(r.request.url);r.abort()
    ctx.route("**/*",route)
    return ctx,outside

def public(browser,src,out):
    with server(src) as (s,url):
        ctx,outside=context(browser,url)
        p=ctx.new_page();errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto(url+"/index.html")
        wav=(src/"audio/duet.wav")
        marker=p.evaluate("""async () => {
            const r=await fetch('/audio/duet.wav',{headers:{Range:'bytes=137-232'}});
            const sha=await crypto.subtle.digest('SHA-256',await r.arrayBuffer());
            const e=await fetch('/audio/duet.wav',{headers:{Range:'bytes=999999999999-'}});
            return [r.status,r.headers.get('content-range'),Array.from(new Uint8Array(sha),b=>b.toString(16).padStart(2,'0')).join(''),e.status];
        }""")
        with wav.open("rb") as f:f.seek(137);sha=hashlib.sha256(f.read(96)).hexdigest()
        assert marker==[206,f"bytes 137-232/{wav.stat().st_size}",sha,416],marker
        p.locator("#seek").evaluate("(e) => { e.value=171; e.dispatchEvent(new Event('input',{bubbles:true})); }")
        p.locator("#toggle").click()
        p.wait_for_function("Number(document.querySelector('#seek').value)>171.1",timeout=12000)
        p.screenshot(path=out/"public-native-seek.png")
        native=[r for r in s.requests if r[0]=="/audio/duet.wav" and r[1] and r[2]==206 and r[1]!="bytes=137-232"]
        assert native,native
        assert not errors and not outside,(errors,outside)
        dump(out,"public-range.json",{"explicit_bytes":marker,"native_partial_responses":native,"seek_seconds":p.locator("#seek").input_value(),"browser":browser.version})
        ctx.close()

def blind(browser,src,out,order,baseline=False):
    with server(src) as (s,url):
        flip=order=="ba"
        routeA="two" if flip else "one"
        routeB="one" if flip else "two"
        s.fail_path=f"/audio/windows/01/{routeA}.flac"
        ctx,outside=context(browser,url,**({"viewport":{"width":360,"height":780},"is_mobile":True,"has_touch":True} if flip else {"viewport":{"width":1120,"height":900}}))
        p=ctx.new_page();errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto(f"{url}/listen.html?cue=1&order={order}")
        expected=lambda cue:f"第 {cue} 段"
        def cue(i): p.get_by_role("button",name=expected(i),exact=True).click()
        if baseline:
            before=export(p)
            evidence={"upfront_key":any(r[0]=="/blind-data.js" for r in s.requests),"empty_reveal_enabled":p.locator("#reveal").is_enabled(),"schema":before["schema"]}
            dump(out,"baseline-discriminator.json",evidence)
            assert evidence["upfront_key"] or evidence["empty_reveal_enabled"],evidence
            ctx.close();return
        expect(p.locator("#reveal")).to_be_disabled()
        expect(p.locator("#playDry")).to_be_hidden()
        assert not any(r[0]=="/blind-data.js" for r in s.requests)
        # Fill some deliberately non-listening fixtures, while leaving real blanks in all six cues.
        for i in range(1,7):
            cue(i)
            p.locator("#noteA" if i%2 else "#noteB").fill(f"TECH_ONLY_{order}_{i}")
        cue(1)
        p.locator("#playA").click()
        expect(p.locator("#status")).to_contain_text("指纹不符",timeout=12000)
        expect(p.locator("#reveal")).to_be_disabled()
        broken=export(p)
        fail=broken["playback"][-1]
        assert fail["failure_reason"]=="hash_mismatch" and fail["playback_seq"] is None and not fail["source_verified"],fail
        assert fail["received_sha256"]!=fail["source_sha256"]
        assert broken["first_reveal"] is None and broken["locked_at"] is None
        dump(out,f"{order}-damaged.json",broken)
        for suffix in ("A","B"):
            p.locator("#play"+suffix).click()
            expect(p.locator("#status")).to_contain_text(f"{suffix} 已播完",timeout=26000)
        expect(p.locator("#reveal")).to_be_enabled()
        before=export(p)
        assert not any(r[0]=="/blind-data.js" for r in s.requests)
        p.locator("#reveal").click()
        p.locator("#cancelReveal").click()
        cancelled=export(p)
        assert cancelled["locked_at"] is None and cancelled["first_reveal"] is None,cancelled
        assert not any(r[0]=="/blind-data.js" for r in s.requests)
        p.screenshot(path=out/f"{order}-before-lock.png")
        p.locator("#reveal").click()
        p.locator("#confirmReveal").click()
        expect(p.locator("#answer")).to_be_visible()
        expect(p.locator("#playDry")).to_be_visible()
        for i in range(1,7):
            cue(i)
            assert p.locator("#noteA").evaluate("(e)=>e.readOnly")
            assert p.locator("#noteB").evaluate("(e)=>e.readOnly")
            assert p.locator("#noteSame").evaluate("(e)=>e.readOnly")
            # Hostile synthetic event probes immutability of recorded first answers, not a human action.
            p.locator("#noteA").evaluate("(e)=>{e.value='TECH_MUTATION';e.dispatchEvent(new Event('input',{bubbles:true}));}")
            if i!=1: expect(p.locator("#playDry")).to_be_hidden()
            else: p.locator("#postNote").fill("TECH_ONLY_POST_REVEAL")
        cue(1)
        after=export(p)
        assert after["locked_at"] and after["first_reveal"]["cue"]==1 and after["locked_at"]<=after["first_reveal"]["at"],after
        for first,last in zip(before["records"],after["records"],strict=True):
            fields={k:first[k] for k in ("A","B","common")}
            assert fields==last["before_any_reveal"]=={k:last[k] for k in fields},last
            assert bool(last["revealed"])==(last["cue"]==1),last
            assert last["post_reveal_note"]==("TECH_ONLY_POST_REVEAL" if last["cue"]==1 else "")
        healthy=after["playback"][1:]
        assert [(x["track"],x["source"].split("/")[-1],x["playback_seq"]) for x in healthy]==[("A",routeA+".flac",1),("B",routeB+".flac",2)]
        for ev in healthy:
            assert ev["status"]=="ended" and ev["source_verified"] and ev["received_sha256"]==ev["source_sha256"] and ev["position_seconds"]>0,ev
        assert sum(r[0]=="/blind-data.js" for r in s.requests)==1,s.requests
        assert s.faulted and not errors and not outside,(s.requests,errors,outside)
        p.screenshot(path=out/f"{order}-after-lock.png")
        dump(out,f"{order}-before.json",before);dump(out,f"{order}-after.json",after)
        dump(out,f"{order}-http.json",{"records":s.requests,"browser":browser.version,"participant_responses":0})
        ctx.close()

if __name__=="__main__":
    mode,folder,dst=sys.argv[1:]
    src=Path(folder).resolve();out=Path(dst).resolve();out.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=["--no-sandbox","--disable-dev-shm-usage"])
        if mode=="baseline": blind(browser,src,out,"ab",baseline=True)
        elif mode=="public": public(browser,src,out)
        elif mode in ("ab","ba"): blind(browser,src,out,mode)
        else:raise AssertionError(mode)
        browser.close()
