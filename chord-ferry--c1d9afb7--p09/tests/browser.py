"""Exercise the loopback-served UI and render its production synthesizer offline."""
import argparse
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE=Path(__file__).resolve().parents[1]
P=argparse.ArgumentParser()
P.add_argument("--output",type=Path,default=BASE/"evidence")
args=P.parse_args(); dest=args.output;dest.mkdir(parents=True,exist_ok=True)
proof=json.loads((BASE/"evidence"/"route-proof.json").read_text())
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=BASE)) as http, sync_playwright() as pw:
    Thread(target=http.serve_forever,daemon=True).start()
    origin=f"http://127.0.0.1:{http.server_port}/"
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    log={"browser":browser.version,"events":[]}
    errors=[]; external=[]
    def watch(page):
        page.on("pageerror",lambda error:errors.append(str(error)))
        def guard(request_route):
            if request_route.request.url.startswith(origin): request_route.continue_()
            else:
                external.append(request_route.request.url)
                request_route.abort()
        page.route("**/*",guard)
        page.goto(origin)
    ctx=browser.new_context(viewport={"width":1280,"height":850},reduced_motion="reduce")
    ctx.add_init_script("""window.heard=[];const start=OscillatorNode.prototype.start;
    OscillatorNode.prototype.start=function(...args){window.heard.push(this.frequency.value);return start.apply(this,args);};""")
    page=ctx.new_page();watch(page)
    def act(i):
        page.keyboard.press(str(i+1))
        assert page.locator("#sail").is_enabled()
        page.keyboard.press("Enter")
    def restart():
        page.locator("#restart").click()
        page.locator("#confirm-restart").click()
    def route(i):
        page.locator("#book").click()
        page.locator('[data-route="'+str(i)+'"]').click()
    for choice in proof[0]["legalDeadEnds"][0]:act(choice)
    assert "No passage fits" in page.locator("#feedback").inner_text()
    page.keyboard.press("z")
    assert "No passage fits" not in page.locator("#feedback").inner_text()
    restart()
    for i,p in enumerate(proof):
        route(i)
        if i==0:
            rejected=page.evaluate("live().options.findIndex(o=>o.reasons.length)")
            page.keyboard.press(str(rejected+1)); assert page.locator("#sail").is_disabled()
            page.keyboard.press("Enter");assert page.locator("#undo").is_disabled()
        for j,choice in enumerate(p["best"]["path"]):
            act(choice)
            if (i,j)==(1,1):
                page.keyboard.press(str(p["best"]["path"][2]+1));page.locator("#chart-name").click()
                page.screenshot(path=str(dest/"desktop.png"),full_page=True)
                preview=page.locator(".voice strong").all_text_contents()
                assert preview==["D3 → E3","B♭3 → C4","G4 → G4"]
                page.locator("#crossing").select_option("1")
                assert page.locator(".voice strong").all_text_contents()==["C3 → D3","A3 → A3","F4 → F4"]
                page.evaluate("window.heard=[]")
                page.locator('[data-voice="0"]').click()
                page.wait_for_function("window.heard.length===2")
                solo=page.evaluate("window.heard")
                assert all(abs(f1-f2)<.001 for f1,f2 in zip(solo,[130.81278265,146.83238396]))
                assert page.locator('#crossing').input_value()=="1"
                page.keyboard.press("3")
                assert page.locator('#crossing').input_value()=="3"
                assert page.locator(".voice strong").all_text_contents()==preview
                log["soloHistoricalBassHz"]=solo
                before=page.evaluate("JSON.stringify(live().path)");page.reload()
                assert page.evaluate("JSON.stringify(live().path)")==before
        assert page.locator("#move-title").inner_text()=="Cadence reached."
        assert page.evaluate("live().used")==p["best"]["cost"]
        log["events"].append({"route":p["route"],"cost":p["best"]["cost"],"cadence":True})
    page.locator("#listen").click();assert "Stop" in page.locator("#listen").inner_text()
    page.locator("#listen").click();assert "Listen" in page.locator("#listen").inner_text()
    page.locator("#sail").click();assert page.locator("dialog").is_visible()
    assert len(page.locator(".book-entry small").all_text_contents())==5
    assert all("Best" in e for e in page.locator(".book-entry small").all_text_contents())
    page.keyboard.press("Escape");route(0);restart()
    for choice in proof[0]["alternate"]["path"]:act(choice)
    assert "6 travel" in page.locator(".win-record").inner_text()
    # Independently inspect the waveform, including energy at each requested pitch.
    audio=page.evaluate("""async()=>{const rate=44100,ctx=new OfflineAudioContext(1,rate*2,rate);
    FerryAudio.schedule(ctx,ctx.destination,[[48,55,64],[48,57,64]]);const data=(await ctx.startRendering()).getChannelData(0);
    function amplitude(note,start){const f=440*2**((note-69)/12);let a=0,b=0;
      for(let i=0;i<8192;i++){const phase=2*Math.PI*f*i/rate;a+=data[start+i]*Math.sin(phase);b+=data[start+i]*Math.cos(phase);}return 2*Math.hypot(a,b)/8192;}
    const peaks=[...Array(2)].map((_,i)=>{const s=Math.round((.07+i*.58)*rate);return [48,55,57,64].map(n=>amplitude(n,s));});
    let peak=0,energy=0;for(const v of data){peak=Math.max(peak,Math.abs(v));energy+=v*v;}return {rate,peak,rms:Math.sqrt(energy/data.length),amplitude:peaks};}""")
    assert .08<audio["peak"]<1 and audio["rms"]>.015
    a,b=audio["amplitude"];assert min(a[0],a[1],a[3],b[0],b[2],b[3])>.015
    assert a[1]>a[2]*3 and b[2]>b[1]*3
    log["audio"]=audio
    page.locator("#guide").click();assert page.locator("dialog").is_visible()
    page.keyboard.press("Escape");ctx.close()
    mobile=browser.new_context(viewport={"width":390,"height":844},has_touch=True,is_mobile=True,device_scale_factor=1)
    p=mobile.new_page();watch(p)
    p.locator("#book").tap();p.locator('[data-route="1"]').tap()
    for _ in range(2):
        p.locator('[data-pick="2"]').tap();p.locator("#sail").tap()
    p.locator('[data-pick="2"]').tap()
    assert "landing 03" in p.locator("#landing").inner_text().lower()
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    pairs=p.locator(".voice strong").all_text_contents()
    moves=p.locator(".interval").all_text_contents()
    assert pairs==["D3 → E3","B♭3 → C4","G4 → G4"] and moves==["↑2 semitones","↑2 semitones","Held"]
    log["mobilePreview"]={"pitchPairs":pairs,"movement":moves,"pitchFontPx":p.locator(".voice strong").first.evaluate("e=>getComputedStyle(e).fontSize")}
    p.screenshot(path=str(dest/"mobile.png"),full_page=True)
    p.reload();assert "landing 03" in p.locator("#landing").inner_text().lower()
    p.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('chord-ferry.save.v1','oops')");p.reload();assert p.locator("#undo").is_disabled()
    mobile.close();browser.close()
    assert not errors and not external,(errors,external)
    log.update({"externalRequests":external,"pageErrors":errors,"touchViewport":[390,844],"desktopViewport":[1280,850],"checked":["dead end and undo","illegal Enter","reload path","best retained after higher cost","five completions","replay audio","rendered spectrum","touch","storage corruption","guide and route book","local HTTP only"]})
    (dest/"browser.json").write_text(json.dumps(log,indent=2)+"\n")
    print(json.dumps(log))
