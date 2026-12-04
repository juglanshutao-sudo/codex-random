"""Pinned Playwright Chromium tests. No user data, listening, handmaking or device claim."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
import csv,io,json,os,sys
from datetime import datetime,timezone,timedelta
from playwright.sync_api import expect,sync_playwright

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass

@contextmanager
def serve(src):
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=src)) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:yield f"http://127.0.0.1:{server.server_port}/"
        finally:server.shutdown()

def settings():
    args=["--no-sandbox","--disable-dev-shm-usage","--disable-background-networking","--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1"]
    result={"args":args}
    if os.getenv("CHROMIUM"):result["executable_path"]=os.environ["CHROMIUM"]
    return result

def isolate(ctx,url,report):
    def route(r):
        if r.request.url.startswith(url):r.continue_()
        else:
            report["faults"].append("blocked nonloopback request: "+r.request.url)
            r.abort()
    ctx.route("**/*",route)

def tab(ctx,url,report):
    p=ctx.new_page()
    p.on("pageerror",lambda e:report["faults"].append(str(e)))
    p.goto(url)
    return p

def inkphase(pw,src,out,report):
    # Independent material-space oracle for offbeat ring 5 (44 mm): hand-transcribed half-open arcs
    # and printed +/- reading directions; never import production fit(), geometry or JavaScript.
    phases=[(-1,x) for x in range(2,7)]+[(1,x) for x in range(60,65)]
    black=set(range(36,72))|set(range(4,10))|set(range(19,21))|set(range(29,32))
    def ink(d,p,s):return "B" if (-d*p+s)%72 in black else "W"
    observations=[ink(*phase,-2) for phase in phases]
    nominal=[ink(*phase,0) for phase in phases]
    counts=[sum(x!=ink(*phase,s) for x,phase in zip(observations,phases,strict=True)) for s in range(-2,3)]
    assert "".join(observations)=="WWWWBWBBBB" and counts==[0,2,4,6,8]
    with serve(src) as url,TemporaryDirectory(prefix="inkphase-closed-profile-") as profile:
        def launch():
            c=pw.chromium.launch_persistent_context(profile,**settings(),viewport={"width":390,"height":844})
            isolate(c,url,report)
            return c
        def styles(p):
            expect(p.locator("#edition")).to_have_value("offbeat")
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        def input_values(p):return p.locator(".observed").evaluate_all("xs=>xs.map(s=>s.value)")
        def put(p,items):
            for i,value in enumerate(items):p.locator(".observed").nth(i).select_option(value)
        def save_csv(p,label):
            with p.expect_download() as got:p.locator("#export").click()
            data=got.value.path().read_text()
            assert got.value.suggested_filename=="offbeat-observations.csv"
            got.value.save_as(out/label)
            return list(csv.DictReader(io.StringIO(data)))
        def test_csv(rows,expected,mm):
            assert len(rows)==10
            for i,((d,t),row) in enumerate(zip(phases,rows,strict=True)):
                assert row=={"plate":"offbeat","ring":"5","radius_mm":"44",
                    "direction":"CCW" if d==-1 else "CW","phase":str(t),"angle_deg":str(5*t),
                    "ink_observed":expected[i],"ink_nominal":nominal[i],"calibration_mm":mm},row
        def compare(p,vals,used,best):
            p.locator("#compare").press("Enter")
            expect(p.locator("#matches")).to_contain_text(f"已记 {used}/10 格")
            expect(p.locator("#diagnosis")).to_contain_text("相异格数依次为 "+"、".join(map(str,vals))+"。")
            expect(p.locator("#diagnosis")).to_contain_text(f"最少相异 0 格的偏移候选为 {best}。")
        c=launch()
        try:
            p=tab(c,url+"index.html#e=2&r=4&p=10&d=1",report)
            expect(p.locator("#workLink")).to_have_attribute("href","workbook.html#offbeat")
            p.locator("#workLink").press("Enter")
            styles(p)
            p.locator("#length").fill("51.5")
            put(p,observations)
            expect(p.locator("#scale")).to_contain_text("103.00%")
            expect(p.locator("#scale")).to_contain_text("123.60 mm")
            compare(p,counts,10,"-2")
            test_csv(save_csv(p,"durable-synthetic-offbeat.csv"),observations,"51.5")
        finally:c.close()
        c=launch()
        try:
            p=tab(c,url+"workbook.html#offbeat",report)
            report["browser"]=p.evaluate("navigator.userAgent")
            styles(p)
            assert input_values(p)==observations
            expect(p.locator("#length")).to_have_value("51.5")
            compare(p,counts,10,"-2")
            p.screenshot(path=out/"inkphase-profile-restored.png",full_page=True)
            # Inject write denial in this tab only. App must explicitly communicate temporary mode,
            # keep the draft when switching editions, and not overwrite data in the persisted profile.
            q=c.new_page();q.on("pageerror",lambda e:report["faults"].append(str(e)))
            q.add_init_script("""(() => {
              const orig=Storage.prototype.setItem;
              Storage.prototype.setItem=function(k,v) {
                if(this===window.localStorage&&k.startsWith('inkphase.paper.1.'))
                  throw new DOMException('QA write limit','QuotaExceededError');
                return orig.call(this,k,v);
              };
            })()""")
            q.goto(url+"workbook.html#offbeat")
            q.locator("#length").fill("48.25")
            temporary=observations.copy();temporary[3]=""
            q.locator(".observed").nth(3).select_option("")
            expect(q.locator("#saved")).to_contain_text("只暂存")
            q.locator("#edition").select_option("opening")
            assert input_values(q)==[""]*10
            q.locator("#edition").select_option("offbeat")
            assert input_values(q)==temporary
            expect(q.locator("#length")).to_have_value("48.25")
            compare(q,[0,1,3,5,7],9,"-2")
            test_csv(save_csv(q,"TECH_ONLY-denied-write-export.csv"),temporary,"48.25")
            p.reload()
            assert input_values(p)==observations
            expect(p.locator("#length")).to_have_value("51.5")
            report["witness"]={"direction_and_angles":phases,"independent_nominal":nominal,"offset_minus_two":observations,
                "profile_restart_durable":True,"five_offsets_mismatch":counts,"denied_write_sparse_mismatch":[0,1,3,5,7],
                "temporarily_exported_without_overwriting_other_tab":True}
        finally:c.close()

def thumbstage(pw,src,out,report):
    with serve(src) as url:
        browser=pw.chromium.launch(**settings())
        report["browser"]=browser.version
        c=browser.new_context(viewport={"width":390,"height":844},reduced_motion="reduce")
        isolate(c,url,report)
        p=c.new_page();p.on("pageerror",lambda e:report["faults"].append(str(e)))
        stamp=datetime(2026,12,4,12,0,0,tzinfo=timezone.utc)
        p.clock.install(time=stamp)
        p.clock.pause_at(stamp+timedelta(seconds=1))
        p.goto(url)
        def next_time(ms):p.clock.run_for(ms)
        def ctl(name):p.locator("#"+name).press("Enter")
        def leaf(grip,num):
            expect(p.locator("#leafNo")).to_have_text(f"LEAF {num:02}")
            expect(p.locator("#plate")).to_have_attribute("src",f"plates/{num:02}.svg")
            j=(num-(grip+1))//3
            expect(p.locator("#strip button").nth(j)).to_have_attribute("aria-pressed","true")
            assert p.locator("#strip button[aria-pressed=true]").count()==1
            assert p.locator("#plate").evaluate("async im=>{await im.decode();return im.naturalWidth>0}")
        leaf(0,1);ctl("play");next_time(575);leaf(0,1)
        next_time(10);leaf(0,4)
        ctl("loupe")
        expect(p.locator("#detail")).to_be_visible()
        expect(p.locator("#cropImage")).to_have_attribute("href","plates/04.svg")
        expect(p.locator("#crop")).to_have_attribute("aria-label",p.locator("#plate").get_attribute("alt"))
        next_time(1740);leaf(0,4)
        p.keyboard.press("Escape")
        expect(p.locator("#detail")).to_be_hidden();expect(p.locator("#loupe")).to_be_focused()
        leaf(0,4);ctl("play");next_time(600);leaf(0,7)
        p.locator("[data-grip]").nth(2).press("Enter");leaf(2,3)
        next_time(1800);leaf(2,3)
        ctl("play");next_time(600);leaf(2,6)
        p.locator("#strip button").nth(3).press("Enter");leaf(2,12)
        next_time(1800);leaf(2,12)
        ctl("loupe")
        expect(p.locator("#detailTitle")).to_have_text("月光 · 第 4 幕")
        expect(p.locator("#cropImage")).to_have_attribute("href","plates/12.svg")
        expect(p.locator("#crop")).to_have_attribute("aria-label",p.locator("#plate").get_attribute("alt"))
        # Expected crop for public lunar fourth image. Validate projected independent source bounds;
        # author prior browser only exercised sixth crop on first and middle tracks.
        box=list(map(float,p.locator("#crop").get_attribute("viewBox").split()))
        target=[422.5,70.54166666666667,245,142.91666666666666]
        assert all(abs(x-y)<1e-7 for x,y in zip(box,target,strict=True)),box
        assert 0<=box[0]<box[0]+box[2]<=720 and 0<=box[1]<box[1]+box[3]<=420
        p.screenshot(path=out/"thumb-lunar-fourth-interrupted-playback.png",full_page=True)
        p.keyboard.press("Escape");expect(p.locator("#loupe")).to_be_focused()
        p.reload();leaf(0,1)
        expect(p.locator("#playText")).to_have_text("松页表演")
        next_time(2300);leaf(0,1)
        report["witness"]={"controlled_browser_clock":True,"leaf_arithmetic":"1-based leaf = grip(0..2)+1+3*frame(0..7)",
            "loupe_halts_live_scheduler_and_restore_focus":True,"grip_and_thumbnail_cancel_previous_timer":True,
            "lunar_fourth_crop":box,"reload_fresh_default":True,"pointer_devices":"narrow desktop keyboard only"}
        c.close();browser.close()

if __name__=="__main__":
    mode,folder,out=sys.argv[1:]
    src=Path(folder).resolve();out=Path(out);out.mkdir(parents=True,exist_ok=True)
    report={"case":mode,"pass":False,"faults":[]}
    try:
        with sync_playwright() as pw:
            {"ink":inkphase,"thumb":thumbstage}[mode](pw,src,out,report)
            assert not report["faults"],report["faults"]
            report["pass"]=True
    except Exception as e:
        report["error"]=str(e);raise
    finally:
        (out/"receipt.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
