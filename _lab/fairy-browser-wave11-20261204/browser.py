"""Pinned Playwright Chromium tests. No user data, listening, handmaking or device claim."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
import hashlib,json,os,re,sys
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

def dialect(pw,src,out,report):
    with serve(src) as url,TemporaryDirectory(prefix="dialect-closed-profile-") as profile:
        def launch(width):
            context=pw.chromium.launch_persistent_context(profile,**settings(),viewport={"width":width,"height":900})
            isolate(context,url,report)
            return context
        def choose(p,k,value,key="Enter"):
            p.locator(f'[data-{k}="{value}"]').press(key)
        def case(p,key):choose(p,"file",key)
        def root(p,value):choose(p,"root",value,"Space")
        c=launch(1170)
        try:
            p=tab(c,url,report)
            case(p,"weight")
            choose(p,"choice","u");choose(p,"act","rule")
            root(p,"sun");choose(p,"act","roots")
            expect(p.locator("#work")).to_contain_text("还有一种")
            root(p,"zun");choose(p,"act","roots")
            p.locator("#word").fill("sun");p.locator("#word").press("Enter")
            choose(p,"evidence","r3");choose(p,"act","certify")
            # r3 excludes *, i and iu; r3 alone retains a/u for each root, two more than full evidence.
            expect(p.get_by_role("status")).to_contain_text("另有 2 个解释")
            choose(p,"evidence","r5");choose(p,"act","certify")
            expect(p.locator(".proof-receipt")).to_contain_text("最小充分证据 · 2 张")
            expect(p.locator("#progress")).to_have_text("已归档 1 / 3")
            receipt=p.locator(".proof-receipt").inner_text()
            receipt_all=p.locator(".proof-receipt").text_content()
            case(p,"key");choose(p,"choice","i");choose(p,"act","rule")
            root(p,"pum");choose(p,"act","roots");p.locator("#word").fill("auditdraft")
            expect(p.locator("#word")).to_have_value("auditdraft")
            report["before_full_browser_restart"]={"progress":p.locator("#progress").inner_text(),"certificate":receipt}
            p.screenshot(path=out/"dialect-awaiting-prediction.png")
        finally:c.close()
        c=launch(390)
        try:
            p=tab(c,url,report)
            report["browser"]=p.evaluate("navigator.userAgent")
            expect(p.locator('[data-file="key"]')).to_have_attribute("aria-current","page")
            expect(p.locator("#word")).to_have_value("auditdraft")
            case(p,"weight")
            expect(p.locator(".proof-receipt")).to_be_visible()
            assert p.locator(".proof-receipt").inner_text()==receipt
            assert p.locator(".proof-receipt").text_content()==receipt_all
            expect(p.locator('[data-file="weight"] em')).to_be_visible()
            p.screenshot(path=out/"dialect-restored-certificate.png",full_page=True)
            choose(p,"act","reset")
            expect(p.locator("#progress")).to_have_text("已归档 0 / 3")
            expect(p.locator('[data-file="weight"] em')).to_have_count(0)
            case(p,"key")
            expect(p.locator("#word")).to_have_value("auditdraft")
            p.reload();expect(p.locator("#word")).to_have_value("auditdraft")
            case(p,"weight");expect(p.locator(".proof-receipt")).to_have_count(0)
            report["full_browser_restart"]={"draft_retained":True,"certificate_text_exact_before_reset":True,
              "reset_only_weight_after_reload":True,"narrow_desktop_keyboard":390}
        finally:c.close()

def train(pw,src,out,report):
    with serve(src) as url:
        browser=pw.chromium.launch(**settings())
        report["browser"]=browser.version
        ctx=browser.new_context(viewport={"width":390,"height":844},reduced_motion="reduce")
        isolate(ctx,url,report)
        p=tab(ctx,url,report)
        def transform_for(e,step,drift):
            return {i:(e*(1-42/(42+i*step))+(drift*42/(42+i*step) if i==3 else 0),43*(1-42/(42+i*step)),42/(42+i*step)) for i in range(6)}
        def layers():
            records=p.locator("#draw use").evaluate_all("els=>els.map(e=>[e.getAttribute('href'),e.getAttribute('transform')])")
            assert [tag for tag,_ in records]==[f"#plate{i}" for i in range(5,-1,-1)],records
            values={}
            for tag,transform in records:
                m=re.fullmatch(r"translate\(([^ ]+) ([^)]+)\) scale\(([^)]+)\)",transform)
                assert m,transform
                values[int(tag[-1])]=tuple(map(float,m.groups()))
            return values
        def verify(center,eye,step,drift):
            exp=transform_for(center+eye,step,drift)
            actual=layers()
            assert all(abs(x-y)<1e-8 for i in actual for x,y in zip(actual[i],exp[i],strict=True)),(actual,exp)
            return actual
        def key_value(selector,end_key,arrow,n):
            loc=p.locator(selector)
            loc.press(end_key)
            for _ in range(n):loc.press(arrow)
        ports=p.locator("#ports button")
        ports.nth(2).press("Enter")
        expect(p.locator("#title")).to_have_text("守灯的人")
        p.locator("#cal summary").press("Enter")
        expect(p.locator("#cal")).to_have_attribute("open","")
        baseline=verify(146,0,8,0)
        # Use real keyboard range controls at non-default fractional eye and gap values, and negative drift.
        key_value("#eye","End","ArrowLeft",3)
        key_value("#gap","Home","ArrowRight",3)
        key_value("#drift","Home","ArrowRight",7)
        expect(p.locator("#offset")).to_have_text("2.25 mm")
        expect(p.locator("#gapRead")).to_have_text("7.5 mm")
        expect(p.locator("#driftRead")).to_have_text("-4.5 mm")
        shifted=verify(146,2.25,7.5,-4.5)
        assert shifted[0]==baseline[0]==(0,0,1) and shifted[3]!=baseline[3]
        data_before=p.locator("#view").screenshot(path=out/"train-calibrated.png")
        count_before=p.locator("#reading").inner_text()
        assert "37.5 mm 深" in count_before
        p.locator("#mode").press("Enter")
        expect(p.locator("#mode")).to_have_attribute("aria-pressed","true")
        expect(p.locator("#cal")).to_be_hidden()
        expect(p.locator("#draw polygon")).to_have_count(20)
        side=p.locator("#draw use").evaluate_all("u=>u.map(x=>x.getAttribute('transform'))")
        assert all(x.startswith("matrix(") for x in side)
        data_side=p.locator("#view").screenshot(path=out/"train-side.png")
        p.locator("#mode").press("Enter")
        expect(p.locator("#mode")).to_have_attribute("aria-pressed","false")
        assert verify(146,2.25,7.5,-4.5)==shifted
        expect(p.locator("#reading")).to_have_text(count_before)
        data_after=p.locator("#view").screenshot(path=out/"train-back-to-aperture.png")
        assert data_before==data_after and data_before!=data_side,"Side switch changed calibrated aperture or its raster did not differ"
        ports.nth(1).press("Enter")
        expect(p.locator("#offset")).to_have_text("0 mm")
        verify(90,0,7.5,-4.5)
        p.reload()
        expect(p.locator("#cal")).not_to_have_attribute("open","")
        expect(p.locator("#offset")).to_have_text("0 mm")
        verify(34,0,8,0)
        report["digital_calibration"]={"last_right_view_reading":count_before,"layer_projection_all_six":shifted,
            "side_controls_not_lost":True,"svg_raster_before_and_after_exact":hashlib.sha256(data_before).hexdigest(),
            "side_raster_distinct":hashlib.sha256(data_side).hexdigest(),"new_aperture_resets_eye_but_keeps_active_calibration":True,
            "fresh_navigation_resets_fixed_defaults_not_persistent_save":True}
        ctx.close();browser.close()

if __name__=="__main__":
    mode,folder,out=sys.argv[1:];src=Path(folder).resolve();out=Path(out);out.mkdir(parents=True,exist_ok=True)
    report={"case":mode,"pass":False,"faults":[]}
    try:
        with sync_playwright() as pw:
            {"dialect":dialect,"train":train}[mode](pw,src,out,report)
            assert not report["faults"],report["faults"]
            report["pass"]=True
    except Exception as e:
        report["error"]=str(e);raise
    finally:
        (out/"receipt.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
