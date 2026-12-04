"""Native offline K17 document, Playwright Chromium. No human/sound-output inference."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import hashlib
import json
import os
import shutil
import sys
import tempfile
from playwright.sync_api import Error,expect,sync_playwright

def prove_network_policy(context, standalone_url, report):
    """Separate real loopback canary, never a resource or test field of K17."""
    hits=[]; routed=[]
    class Canary(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass
        def do_GET(self):
            hits.append(self.path)
            self.send_response(200)
            self.send_header("Content-Type","text/plain")
            self.send_header("Cache-Control","no-store")
            self.end_headers()
            self.wfile.write(b"K17 TECH_ONLY independent loopback canary")
    server=ThreadingHTTPServer(("127.0.0.1",0),Canary)
    worker=Thread(target=server.serve_forever,daemon=True)
    worker.start()
    base=f"http://127.0.0.1:{server.server_port}"
    def allowed(url):
        return url==standalone_url or url.startswith(("data:","blob:"))
    def route(r):
        if allowed(r.request.url):
            r.continue_()
        else:
            routed.append(r.request.url)
            r.abort("blockedbyclient")
    def expect_navigation_failure(page,destination,expected):
        try:
            page.goto(destination,timeout=8000)
        except Error as e:
            assert expected in str(e),str(e)
            return expected
        raise AssertionError(f"Canary should fail with {expected}")
    probe=context.new_page()
    try:
        context.set_offline(False)
        result=probe.goto(base+"/online-positive",timeout=8000)
        assert result is not None and result.status==200
        assert probe.locator("body").inner_text()=="K17 TECH_ONLY independent loopback canary"
        assert "/online-positive" in hits, hits
        before_offline=list(hits)
        context.set_offline(True)
        offline_error=expect_navigation_failure(probe,base+"/engine-offline-negative",
                                                  "net::ERR_INTERNET_DISCONNECTED")
        assert hits==before_offline,hits
        # Prove our independent deny-by-default route actually intercepts an
        # otherwise reachable HTTP request. This never loads the real subject.
        context.set_offline(False)
        context.route("**/*",route)
        route_error=expect_navigation_failure(probe,base+"/route-negative",
                                                "net::ERR_BLOCKED_BY_CLIENT")
        assert hits==before_offline and routed==[base+"/route-negative"],(hits,routed)
        routed.clear()
        context.set_offline(True)
        report["network_controls"]={"online_loopback_http_status":200,
            "engine_offline_error":offline_error,"route_guard_error":route_error,
            "server_received_negative_requests":False,
            "offline_preserved_for_subject":True,"canary_is_not_subject_activity":True}
    finally:
        probe.close()
        server.shutdown()
        server.server_close()
        worker.join()
    return allowed,routed


def main(source,out):
    expected=hashlib.sha256((source/"recording/night-shift.mp3").read_bytes()).hexdigest()
    report={"pass":False,"participant_responses":0,"scope":"actual standalone file URL, isolated from project; native transport and JSON only"}
    out.mkdir(parents=True,exist_ok=True)
    technical=out/"TECH_ONLY"
    technical.mkdir(exist_ok=False)
    try:
        with tempfile.TemporaryDirectory(prefix="K17-independent-") as tmp, sync_playwright() as p:
            standalone=Path(tmp)/"K17.html"
            shutil.copyfile(source/"K17.html",standalone)
            assert [x.name for x in standalone.parent.iterdir()]==["K17.html"]
            url=standalone.as_uri()
            browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None,args=[
                "--no-sandbox","--disable-dev-shm-usage","--disable-background-networking",
                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1","--no-proxy-server"])
            report["chromium"]=browser.version
            ctx=browser.new_context(viewport={"width":960,"height":930},accept_downloads=True,
                                    service_workers="block")
            allowed,blocked=prove_network_policy(ctx,url,report)
            requests=[];errors=[];downloads=[]
            page=ctx.new_page()
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:requests.append(r.url.split(",",1)[0] if r.url.startswith("data:") else r.url))
            page.on("download",lambda d:downloads.append(d.suggested_filename))
            page.goto(url)
            location=page.evaluate("({href:location.href,protocol:location.protocol,navigator_onLine:navigator.onLine})")
            assert location["href"]==url and location["protocol"]=="file:",location
            report["subject_location"]={"scheme":"file:","navigator_onLine_diagnostic":location["navigator_onLine"]}
            expect(page).to_have_title("试听单 K17")
            audio=page.locator("audio")
            page.wait_for_function("document.querySelector('audio').readyState>=1")
            duration=audio.evaluate("a=>a.duration")
            assert 77.9<duration<78.4,duration
            media=lambda: audio.evaluate("""a=>({t:a.currentTime,paused:a.paused,ended:a.ended,
              intervals:Array.from({length:a.played.length},(_,i)=>[a.played.start(i),a.played.end(i)])})""")
            def toggle():
                # Chromium's native audio left play/pause control, not a product simulation.
                pos=audio.bounding_box()
                audio.click(position={"x":17,"y":pos["height"]/2})
            def seek(t):
                audio.evaluate("(a,t)=>a.currentTime=t",t)
                page.wait_for_function("t=>{const a=document.querySelector('audio');return !a.seeking&&Math.abs(a.currentTime-t)<.08}",arg=t)
            def mark(label):
                page.locator("#mark").click()
                page.locator("#marks li input").last.fill(label)
                return media()
            def wait_media(expr):
                page.wait_for_function(f"() => {{const a=document.querySelector('audio');return {expr};}}",timeout=7000)
            toggle();wait_media("!a.paused && a.currentTime>1.10")
            toggle();wait_media("a.paused")
            first=mark("TECH_ONLY_FIRST")
            seek(29.5);toggle();wait_media("!a.paused && a.currentTime>30.10");toggle();wait_media("a.paused")
            middle=mark("TECH_ONLY_REMOVE")
            keep=mark("TECH_ONLY_MIDDLE_KEEP")
            assert abs(keep["t"]-middle["t"])<.05
            page.locator("#marks li").nth(1).get_by_role("button",name="移除此标记").click()
            expect(page.locator("#marks li")).to_have_count(2)
            seek(duration-1.35);toggle();wait_media("a.ended")
            third=mark("TECH_ONLY_END")
            assert all((stop-start)>0.35 for start,stop in third["intervals"]) and len(third["intervals"])==3,third
            assert third["intervals"][0][1]<4 and third["intervals"][1][0]>28 and third["intervals"][1][1]<34
            assert third["intervals"][2][0]>duration-2 and abs(third["intervals"][2][1]-duration)<.07
            out_button=page.get_by_role("button",name="下载我的记录")
            page.evaluate("""document.querySelector('form').addEventListener('invalid', (e)=>{
              document.documentElement.dataset.qaInvalid=e.target.id;
            }, true)""")
            out_button.click()
            assert not page.locator("form").evaluate("f=>f.checkValidity()") and not downloads,downloads
            assert page.locator("html").get_attribute("data-qa-invalid") in ["experience","device","prior"]
            page.locator("#experience").fill("TECH_ONLY automated offline transport; no listening was conducted.")
            page.locator("#device").select_option(label="没有听到输出")
            page.locator("#prior").select_option(label="看过")
            with page.expect_download() as r:out_button.click()
            receipt=json.loads(r.value.path().read_text())
            assert r.value.suggested_filename=="K17-listening.json"
            assert receipt["schema"]=="listening-report/1" and receipt["sample"]=="K17" and receipt["audio_sha256"]==expected
            assert receipt["device"]=="没有听到输出" and receipt["prior_knowledge"]=="看过" and receipt["description"].startswith("TECH_ONLY")
            assert receipt["ended_events"]==1 and receipt["played_intervals"]==third["intervals"],receipt
            for observed,fixture,label in zip(receipt["marks"],[first,keep,third],["TECH_ONLY_FIRST","TECH_ONLY_MIDDLE_KEEP","TECH_ONLY_END"],strict=True):
                assert observed["note"]==label and abs(observed["second"]-fixture["t"])<.0011
            assert len(downloads)==1 and not errors and not blocked,(downloads,errors,blocked)
            assert all(allowed(req) for req in requests),requests
            r.value.save_as(technical/"TECH_ONLY-K17-transport-fixture.json")
            page.screenshot(path=technical/"TECH_ONLY-offline-report.png",full_page=True)
            report.update(pass_scope=True, requests=["file:///…/K17.html" if r==url else r for r in requests],
                          native_duration=duration,embedded_mp3_sha256=expected,native_played_intervals=third["intervals"],native_ended_events=1)
            report["pass"]=True
            ctx.close();browser.close()
    except Exception as e:
        report["failure"]=str(e) or repr(e);raise
    finally:
        (out/"receipt.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
