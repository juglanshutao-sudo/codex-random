"""Scope-specific genuine Chromium probes: neither audio audition nor real touchscreen."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Event, Thread
import json,os,sys,time
from playwright.sync_api import sync_playwright,expect

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        path=self.path.split("?")[0]
        self.server.requests.append((path,self.headers.get("Range")))
        if self.server.audio_fault and path=="/audio/mooring.flac" and not self.server.failed:
            self.server.failed=True
            if self.server.hold503:
                self.server.release.wait(15)
            self.send_error(503)
            return
        if self.server.audio_fault and path=="/audio/weft.flac":time.sleep(0.65)
        try: super().do_GET()
        except (BrokenPipeError,ConnectionResetError): pass

@contextmanager
def host(src,audio_fault):
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=src)) as s:
        s.audio_fault=audio_fault;s.failed=False;s.requests=[];s.hold503=False;s.release=Event()
        Thread(target=s.serve_forever,daemon=True).start()
        try:yield s,f"http://127.0.0.1:{s.server_port}/"
        finally:s.shutdown()

def setup(browser,url,errors,**kwargs):
    ctx=browser.new_context(**kwargs)
    def route(r):
        if r.request.url.startswith(url):r.continue_()
        else:errors.append("blocked external request: "+r.request.url);r.abort()
    ctx.route("**/*",route)
    return ctx

def tab(ctx,url,errors):
    p=ctx.new_page();p.on("pageerror",lambda e:errors.append(str(e)));p.goto(url);return p

def main_case(browser,src,out,report,baseline):
    with host(src,True) as (s,url):
        ctx=setup(browser,url,report["errors"],viewport={"width":1080,"height":850})
        # Capture production-created HTMLAudioElements without altering play/pause, decoder or event dispatch.
        ctx.add_init_script("""(() => {
            window.qaAudio=[];
            Audio = new Proxy(Audio,{construct(C,args,newTarget) {
              const a=Reflect.construct(C,args,newTarget);
              qaAudio.push(a);return a;
            }});
        })();""")
        p=tab(ctx,url,report["errors"])
        native = lambda : p.evaluate("qaAudio.map(a=>[a.currentTime,a.paused,a.seeking,a.readyState,a.currentSrc.split(':')[0]])")
        def ready():expect(p.locator("#error")).to_have_text("",timeout=22000)
        def playing(i,after): p.wait_for_function("([i,t])=>qaAudio[i].currentTime>t&&!qaAudio[i].paused&&!qaAudio[i].seeking",arg=[i,after],timeout=22000)
        def track(x):p.locator(f'[data-track="{x}"]').click()
        def jump(t):
            p.get_by_role("button",name=__import__("re").compile(f"{t} 秒播放")).click()
            ready()
        jump("31.76")
        playing(0,31.91)
        pos0=native()
        track("drift"); ready();playing(1,pos0[0][0]-0.05)
        pos1=native()
        assert pos1[0][1] and pos1[1][0]-pos0[0][0]<1.25,pos1
        track("mooring");expect(p.locator("#error")).to_contain_text("HTTP 503")
        failed=native()
        assert all(t[1] for t in failed) and s.failed,failed
        # Documented retry is transport recovery, not guaranteed continuation after a failed fetch.
        # Capture the first requested target and the final settled native clock separately.
        failed_ui=float(p.locator("#seek").input_value())
        assert abs(failed_ui-failed[1][0])<1.25,(failed_ui,failed)
        p.evaluate("""() => {
          window.qaRetryPositions=[];
          new MutationObserver(() => {
            qaRetryPositions.push({
              visible:Number(document.querySelector('#seek').value),
              busy:document.querySelector('#error').textContent,
              native:qaAudio[2].currentTime, seeking:qaAudio[2].seeking
            });
          }).observe(document.querySelector('#error'),{childList:true,subtree:true,characterData:true});
        }""")
        track("mooring");ready()
        p.wait_for_function("qaAudio[2].readyState>=2&&!qaAudio[2].seeking",timeout=12000)
        retried=native()
        retry_ui=float(p.locator("#seek").input_value())
        retry_trace=p.evaluate("qaRetryPositions")
        reset_after_retry=retry_ui<.20 and failed_ui>30
        assert all(t[1] for t in retried) and retried[2][-1]=="blob" and abs(retry_ui-retried[2][0])<.10,retried
        assert any(x["busy"]=="正在定位…" and abs(x["visible"]-retry_ui)<.2 for x in retry_trace),retry_trace
        report["retry_diagnostic"]={"failure_ui_seconds":failed_ui,"completed_retry_ui_seconds":retry_ui,
            "settled_retry_reset_to_start":reset_after_retry,"states":retry_trace,"native":retried}
        if baseline:
            assert reset_after_retry and retried[2][0]<.06,(failed_ui,retried)
            jump("31.76");playing(2,31.88)
            report["retry_diagnostic"]["explicit_same_cue_recovered_native"] = native()
            p.screenshot(path=out/"expected-red.png")
            ctx.close();return
        assert not reset_after_retry and abs(retry_ui-failed_ui)<.06 and abs(retried[2][0]-failed_ui)<.06,(failed_ui,retry_ui,retried)
        p.wait_for_timeout(350)
        assert abs(native()[2][0]-retried[2][0])<.005 and all(t[1] for t in native())
        p.screenshot(path=out/"retained-paused.png")
        p.locator("#play").click();ready();playing(2,failed_ui+.15)
        report["retry_diagnostic"]["explicit_play_from_retained_position"]=native()
        # Use the actual native keyboard range input; then play and race a delayed track change against a recent target.
        p.locator("#play").click();ready()

        p.locator("#seek").focus();p.keyboard.press("Home");ready()
        assert native()[2][0]<0.06,native()
        jump("20.80");playing(2,20.9)
        pending_before_new = p.evaluate("""() => {
          document.querySelector('[data-track=weft]').click();
          const pending = qaAudio[3].currentSrc === '';
          document.querySelector('[data-track=drift]').click();
          return pending;
        }""")
        assert pending_before_new
        ready();playing(1,20.92)
        expect(p.locator('[data-track="drift"]')).to_have_attribute("aria-pressed","true")
        # Wait for the real delayed HTTP response not a timer-based pretend success.
        p.wait_for_function("qaAudio[3].readyState>=2",timeout=12000)
        final=native()
        assert sum(not t[1] for t in final)==1 and not final[1][1] and final[3][1] and final[1][-1]=="blob",final
        expect(p.locator("#error")).to_have_text("")
        assert sum(path=="/audio/mooring.flac" for path,_ in s.requests)==2,s.requests
        p.screenshot(path=out/"native-last-intent.png")
        report["checks"]={"native_landing":pos0,"phase_aligned_after_switch":pos1,"failed_track":failed,
            "retry_diagnostic":report["retry_diagnostic"],"late_response_cannot_take_over":final,"requests":s.requests}
        ctx.close()


def fault_after_new_input(browser,src,out,report):
    with host(src,True) as (s,url):
        s.hold503=True
        ctx=setup(browser,url,report["errors"],viewport={"width":1060,"height":800})
        p=tab(ctx,url,report["errors"])
        try:
            p.locator("#jumps button").nth(2).click()
            p.wait_for_function("current.currentTime>31.90&&!current.paused")
            p.locator("#play").click()
            expect(p.locator("#error")).to_have_text("")
            with p.expect_request("**/audio/mooring.flac"):
                p.locator('[data-track="mooring"]').click()
            expect(p.locator("#error")).to_have_text("正在定位…")
            p.locator('[data-track="comma-tide"]').click()
            expect(p.locator("#error")).to_have_text("")
            p.locator("#seek").press("Home")
            expect(p.locator("#error")).to_have_text("")
            with p.expect_response(lambda r:r.url.endswith("/audio/mooring.flac") and r.status==503):
                s.release.set()
            p.wait_for_function("tracks.get('mooring').loading===null")
            state=p.evaluate("""() => ({
              track:selected.name,time:current.currentTime,paused:current.paused,
              seek:Number(document.querySelector('#seek').value),error:document.querySelector('#error').textContent,
              playing:[...tracks].filter(([,t])=>!t.audio.paused).map(([k])=>k)
            })""")
            assert state=={"track":"comma-tide","time":0,"paused":True,"seek":0,"error":"","playing":[]},state
            report["late_503_after_home"]=state
        finally:
            s.release.set();ctx.close()

if __name__=="__main__":
    which,folder,output=sys.argv[1:]
    assert which in ("base","candidate")
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    report={"scope":which,"errors":[],"pass":False}
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=["--no-sandbox","--disable-dev-shm-usage","--disable-background-networking","--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1"])
            report["browser"]=browser.version
            src=Path(folder).resolve()
            main_case(browser,src,out,report,which=="base")
            if which=="candidate":fault_after_new_input(browser,src,out,report)
            assert not report["errors"],report["errors"]
            report["pass"]=True
            browser.close()
    except Exception as e:
        report["exception"]=str(e);raise
    finally:
        (out/"receipt.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
