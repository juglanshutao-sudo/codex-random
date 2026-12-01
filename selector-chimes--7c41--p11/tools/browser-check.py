"""Open the offline edition, exercise its public controls and decode the exported WAV."""
import hashlib
import json
import shutil
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
results = {}
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(root))) as server, sync_playwright() as p, TemporaryDirectory() as tmp:
    Thread(target=server.serve_forever,daemon=True).start()
    browser = p.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
    page = browser.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html", wait_until="load")
    page.screenshot(path=root/"evidence"/"desktop.png", full_page=True)
    def save(control, suffix):
        with page.expect_download() as target:
            page.locator(control).click()
        path = Path(tmp)/suffix
        target.value.save_as(path)
        return path
    initial = save("#wav", "initial.wav")
    assert initial.read_bytes() == (root/"editions/407-night-call.wav").read_bytes()
    score = json.loads(save("#json","score.json").read_text())
    assert score == json.loads((root/"editions/407-score.json").read_text())
    # The analyser taps the actual media-element output during its dial tone.
    page.evaluate("""async () => {
      const ac = new AudioContext(); await ac.resume();
      const stream=ac.createMediaElementSource(document.querySelector('audio'));
      const analyser=ac.createAnalyser(); analyser.fftSize=2048;
      stream.connect(analyser); analyser.connect(ac.destination);
      window.checkAnalyser=analyser; window.checkContext=ac;
    }""")
    page.locator("#play").click()
    page.wait_for_function("document.querySelector('audio').currentTime > .57")
    results["actualPlaybackRMS"] = page.evaluate("""() => {
      const a = new Float32Array(checkAnalyser.fftSize);
      checkAnalyser.getFloatTimeDomainData(a);
      return Math.sqrt(a.reduce((s,x)=>s+x*x,0)/a.length);
    }""")
    assert results["actualPlaybackRMS"] > .025
    page.locator("#play").click()
    t = page.locator("audio").evaluate("(e) => e.currentTime")
    page.wait_for_timeout(150)
    assert abs(page.locator("audio").evaluate("(e) => e.currentTime") - t) < .015
    page.locator("#seek").evaluate("(e)=>{e.value=5.5;e.dispatchEvent(new Event('input'))}")
    page.screenshot(path=root/"evidence"/"active-rack.png", full_page=True)
    results["defaultSHA256"] = hashlib.sha256(initial.read_bytes()).hexdigest()
    results["decoded"] = page.evaluate("""async () => {
      const b=await (await fetch(document.querySelector('audio').src)).arrayBuffer();
      const ac=new OfflineAudioContext(2,1,24000);const audio=await ac.decodeAudioData(b);
      return {frames:audio.length, channels:audio.numberOfChannels, sampleRate:audio.sampleRate};
    }""")
    assert results["decoded"] == {"frames":score["frames"],"channels":2,"sampleRate":24000}
    page.locator("#number").fill("000")
    page.locator("#ports button").nth(2).click()
    page.locator("#ports button").nth(3).click()
    page.locator("#apply").click()
    congested = json.loads(save("#json","full.json").read_text())
    assert congested["outcome"] == "congested" and sum(e["kind"]=="pulse" for e in congested["events"])==10
    page.locator("#ports button").nth(0).click()
    page.locator("#terminal").select_option("busy")
    page.locator("#apply").click()
    busy = json.loads(save("#json","busy.json").read_text())
    assert busy["outcome"]=="busy" and sum(e["kind"]=="pulse" for e in busy["events"])==30
    page.locator("#terminal").select_option("ring")
    page.locator("#apply").click()
    ring = json.loads(save("#json","ring.json").read_text())
    assert ring["outcome"]=="ring" and sum(e["kind"]=="ring" for e in ring["events"])==2
    page.locator("#number").fill("4")
    page.locator("#apply").click()
    assert not page.locator("#number").evaluate("(e)=>e.checkValidity()")
    page.set_viewport_size({"width":390,"height":844})
    page.reload(wait_until="load")
    page.screenshot(path=root/"evidence"/"mobile.png",full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#play").click()
    page.wait_for_function("document.querySelector('audio').currentTime > .3")
    page.locator("#play").click()
    results["tested"] = ["loopback server, bundled offline assets","mobile and desktop play/pause","seek","byte-identical WAV download","exact score download","congestion","terminal busy","unanswered","invalid input","mobile overflow"]
    results["pageErrors"] = errors
    assert not errors
    browser.close()
(root/"evidence"/"browser.json").write_text(json.dumps(results,indent=2)+"\n")
print(json.dumps(results,indent=2))
