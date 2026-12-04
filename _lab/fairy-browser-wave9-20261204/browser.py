"""Scope-specific genuine Chromium probes: neither audio audition nor real touchscreen."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json,os,sys,time
from playwright.sync_api import sync_playwright,expect

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        path=self.path.split("?")[0]
        self.server.requests.append((path,self.headers.get("Range")))
        if self.server.audio_fault and path=="/audio/mooring.flac" and not self.server.failed:
            self.server.failed=True
            self.send_error(503)
            return
        if self.server.audio_fault and path=="/audio/weft.flac":time.sleep(0.65)
        try: super().do_GET()
        except (BrokenPipeError,ConnectionResetError): pass

@contextmanager
def host(src,audio_fault):
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=src)) as s:
        s.audio_fault=audio_fault;s.failed=False;s.requests=[]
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

def test_comma(browser,src,out,report):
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
        assert reset_after_retry or abs(retry_ui-failed_ui)<1.25,(failed_ui,retry_ui)
        report["retry_diagnostic"]={"failure_ui_seconds":failed_ui,"completed_retry_ui_seconds":retry_ui,
            "settled_retry_reset_to_start":reset_after_retry,"states":retry_trace,"native":retried}
        # Explicit re-selection after retry must actually land and play at the same segment.
        jump("31.76");playing(2,31.88)
        report["retry_diagnostic"]["explicit_same_cue_recovered_native"] = native()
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

def set_clip(p,b):p.locator("#import").set_input_files({"name":"clip.json","mimeType":"application/json","buffer":b})
def get_clip(p):
    with p.expect_download() as r: p.locator("#export").click()
    return json.loads(r.value.path().read_bytes())

def test_relay(browser,src,out,report):
    with host(src,False) as (s,url):
        ctx=setup(browser,url,report["errors"],viewport={"width":390,"height":844},has_touch=True,is_mobile=True)
        a=tab(ctx,url,report["errors"]);b=tab(ctx,url,report["errors"])
        a.locator("#up").tap();a.keyboard.press("Space");a.keyboard.press("ArrowLeft");a.keyboard.press("ArrowLeft")
        assert get_clip(a)["record"]=="UWLL"
        b.locator("#stage").select_option("1");b.keyboard.press("ArrowDown")
        # Native controls drive valid untouched saves in two tabs and on reopening.
        c=tab(ctx,url,report["errors"]);assert get_clip(c)["record"]=="D"
        c.locator("#stage").select_option("0");assert get_clip(c)["record"]=="UWLL"
        c.reload();assert get_clip(c)["record"]=="UWLL"
        c.locator("#stage").select_option("1");assert get_clip(c)["record"]=="D"
        file=(src/"evidence/first-missed.json").read_bytes()
        set_clip(c,file);expect(c.locator("#notice")).to_contain_text("已载入胶片")
        c.locator("#replay").click()
        c.locator("#cues").select_option("3")
        expect(c.locator("#outcome")).to_have_text("第 3 拍：向右遇到关闭的 A 门，留在原格。")
        expect(c.locator("#switches")).to_have_text("落脚后A 门打开，从下一拍起生效。")
        expect(c.locator(".gate-track .sel")).to_have_text("·")
        set_clip(c,b'{"version":1,"stage":99}')
        expect(c.locator("#notice")).to_contain_text("原进度保留");expect(c.locator("#frame")).to_have_text("3 / 6")
        assert get_clip(c)==json.loads(file)
        c.locator("#forth").click()
        expect(c.locator("#outcome")).to_have_text("第 4 拍：向右穿过 A 门。")
        expect(c.locator(".gate-track .sel")).to_have_text("开")
        expect(c.locator(".track.record .sel")).to_have_text("驻")
        c.screenshot(path=out/"first-reel-gate.png")
        final=(src/"evidence/final-reel.json").read_bytes()
        set_clip(c,final)
        expect(c.locator("#scene")).to_have_text("放映成功")
        expect(c.locator("#playback")).to_be_hidden()
        c.locator("#replay").click()
        gate_frames=[]
        for n,gate in ((5,"B"),(9,"A"),(13,"B")):
            c.locator("#cues").select_option(str(n))
            expect(c.locator("#outcome")).to_contain_text(f"穿过 {gate} 门")
            gate_cells=c.locator(".gate-track .sel")
            expect(gate_cells.nth(0 if gate=="A" else 1)).to_have_text("开")
            gate_frames.append(c.locator("#outcome").inner_text())
        c.locator("#close").click()
        c.locator("#undo").click();c.reload()
        expect(c.locator("#scene")).to_have_text("借光穿过片门")
        undone=get_clip(c)
        assert undone["live"]==json.loads(final)["live"][:-1]
        c.keyboard.press("ArrowLeft")
        expect(c.locator("#scene")).to_have_text("放映成功")
        assert get_clip(c)==json.loads(final)
        c.screenshot(path=out/"fifth-reel-restored.png",full_page=True)
        report["checks"]={"mutually_preserved_reels":["UWLL","D"],"first_reel_half_step_gate":[3,4],
                          "fifth_reel_crossings":gate_frames,"export_exact_after_undo_reload_finish":True}
        ctx.close()

if __name__=="__main__":
    which,folder,output=sys.argv[1:]
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    report={"scope":which,"errors":[],"pass":False}
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=["--no-sandbox","--disable-dev-shm-usage","--disable-background-networking","--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1"])
            report["browser"]=browser.version
            {"comma":test_comma,"relay":test_relay}[which](browser,Path(folder).resolve(),out,report)
            assert not report["errors"],report["errors"]
            report["pass"]=True
            browser.close()
    except Exception as e:
        report["exception"]=str(e);raise
    finally:
        (out/"receipt.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
