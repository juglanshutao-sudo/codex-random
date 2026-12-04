"""Native offline K17 document, Playwright Chromium. No human/sound-output inference."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import sys
import tempfile
from playwright.sync_api import expect,sync_playwright

def main(source,out):
    expected=hashlib.sha256((source/"recording/night-shift.mp3").read_bytes()).hexdigest()
    report={"pass":False,"participant_responses":0,"scope":"actual standalone file URL, isolated from project; native transport and JSON only"}
    out.mkdir(parents=True,exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix="K17-independent-") as tmp, sync_playwright() as p:
            standalone=Path(tmp)/"K17.html"
            shutil.copyfile(source/"K17.html",standalone)
            assert [x.name for x in standalone.parent.iterdir()]==["K17.html"]
            url=standalone.as_uri()
            browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM"),args=[
                "--no-sandbox","--disable-dev-shm-usage","--disable-background-networking",
                "--host-resolver-rules=MAP * ~NOTFOUND"])
            report["chromium"]=browser.version
            ctx=browser.new_context(viewport={"width":960,"height":930},accept_downloads=True)
            ctx.set_offline(True)
            requests=[];blocked=[];errors=[];downloads=[]
            def allowed(u): return u==url or u.startswith(("data:","blob:"))
            def route(r):
                if allowed(r.request.url):r.continue_()
                else:blocked.append(r.request.url);r.abort()
            ctx.route("**/*",route)
            page=ctx.new_page()
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:requests.append(r.url.split(",",1)[0] if r.url.startswith("data:") else r.url))
            page.on("download",lambda d:downloads.append(d.suggested_filename))
            page.goto(url)
            assert page.evaluate("location.protocol")=="file:" and not page.evaluate("navigator.onLine")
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
            r.value.save_as(out/"TECH_ONLY-K17-listening.json")
            page.screenshot(path=out/"TECH_ONLY-offline-report.png",full_page=True)
            report.update(pass_scope=True, requests=["file:///…/K17.html" if r==url else r for r in requests],
                          native_duration=duration,embedded_mp3_sha256=expected,native_played_intervals=third["intervals"],native_ended_events=1)
            report["pass"]=True
            ctx.close();browser.close()
    except Exception as e:
        report["failure"]=str(e);raise
    finally:
        (out/"receipt.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
