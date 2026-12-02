"""Exercise a local-file playback, a blocked route and a terminal-busy route."""
from pathlib import Path
from tempfile import TemporaryDirectory
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlparse
import hashlib
import json
import sys
import wave
import numpy as np
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
report = {"files":{n: hashlib.sha256((root/n).read_bytes()).hexdigest() for n in
                   ("index.html","engine.js","desk.js","style.css","editions/407-night-call.wav")}}
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root))) as server, TemporaryDirectory() as td, sync_playwright() as p:
    Thread(target=server.serve_forever,daemon=True).start()
    tmp = Path(td)
    b = p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--autoplay-policy=no-user-gesture-required"])
    page = b.new_page(viewport={"width":390,"height":844})
    requested = []
    page.on("request",lambda req:requested.append(req.url))
    errors = []
    page.on("pageerror",lambda ex:errors.append(str(ex)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    page.locator("#play").click()
    aud = page.locator("audio")
    page.wait_for_function("document.querySelector('audio').currentTime > .35")
    assert not aud.evaluate("e=>e.paused")
    page.locator("#play").click()
    t = aud.evaluate("e=>e.currentTime")
    page.wait_for_timeout(170)
    assert t == aud.evaluate("e=>e.currentTime")
    report["loopback_play_pause_seconds"] = t
    def download(id,name):
        with page.expect_download() as resp: page.locator(id).click()
        path=tmp / name
        resp.value.save_as(path)
        return path
    master = download("#wav","master.wav")
    assert master.read_bytes() == (root/"editions/407-night-call.wav").read_bytes()
    initial = json.loads(download("#json","init.json").read_text())
    assert initial["trunk"]==3 and [e["port"] for e in initial["events"] if e["kind"]=="hunt"]==[1,2,3]
    if "--final" in sys.argv:
        lookup = initial["events"]
        rate = initial["rate"]
        cases = [next(e for e in lookup if e["kind"]=="hunt" and e["port"]==2),
                 next(e for e in lookup if e["kind"]=="make" and e["group"]==1 and e["step"]==9)]
        observed = []
        for event in cases:
            at = (event["frame"]+5)/rate
            page.locator("#seek").evaluate("(e,t)=>{e.value=t;e.dispatchEvent(new Event('input'))}",at)
            values = [page.locator("#"+i).inner_text() for i in ["groupLevel","outlet","finalLevel","contact"]]
            sizes = page.locator(".readouts b").evaluate_all("es=>es.map(e=>parseFloat(getComputedStyle(e).fontSize))")
            assert min(sizes)>=12
            observed.append(values)
        assert observed==[["04","02 忙","—","—"],["04","03 已接","09","—"]]
        def samples(path):
            with wave.open(str(path)) as handle:
                assert handle.getframerate()==rate and handle.getnchannels()==2
                return np.frombuffer(handle.readframes(handle.getnframes()),"<i2").reshape(-1,2).astype(int)
        stems = []
        pos = aud.evaluate("e=>e.currentTime")
        for lane in ("0","1","2"):
            page.select_option("#monitor",lane)
            page.wait_for_function("document.querySelector('audio').readyState>=2")
            assert abs(aud.evaluate("e=>e.currentTime") - pos) < 1/rate
            stems.append(samples(download("#wav",f"track-{lane}.wav")))
        difference=int(np.max(abs(sum(stems) - samples(master))))
        assert difference<=2 and all(np.max(abs(s))>1000 for s in stems)
        page.locator("#play").click()
        page.wait_for_function("!document.querySelector('audio').paused")
        before=aud.evaluate("e=>e.currentTime")
        page.select_option("#monitor","0")
        page.wait_for_function("(t)=>document.querySelector('audio').currentTime > t+.13",arg=before)
        assert not aud.evaluate("e=>e.paused")
        page.locator("#play").click()
        page.select_option("#monitor","-1")
        assert download("#wav","restored.wav").read_bytes()==master.read_bytes()
        report["final"] = {"readouts":observed,"min_value_font_px":min(sizes),
                           "stem_sum_max_difference_lsb":difference,"preserved_position":pos,
                           "unchanged_master_after_listen":True, "continued_playing_on_switch":True}
    page.locator("#number").fill("090")
    for i in [2,3]: page.locator("#ports button").nth(i).click()
    page.locator("#apply").click()
    busy = json.loads(download("#json","congested.json").read_text())
    assert busy["outcome"]=="congested" and len([e for e in busy["events"] if e["kind"]=="pulse"])==10
    page.locator("#ports button").nth(3).click()
    page.select_option("#terminal","busy")
    page.locator("#apply").click()
    end = json.loads(download("#json","end.json").read_text())
    assert end["outcome"]=="busy" and end["trunk"]==4
    pulses = [sum(e["kind"]=="pulse" and e["group"]==i for e in end["events"]) for i in range(3)]
    assert pulses==[10,9,10]
    hit = next(e["frame"] for e in end["events"] if e["kind"]=="busy")
    original = download("#wav","end.wav")
    with wave.open(str(original)) as w:
        rate=w.getframerate(); x=np.frombuffer(w.readframes(w.getnframes()),"<i2").reshape(-1,2).astype(float)/32768
    sample=x[hit+rate//10:hit+3*rate//10,0]
    spectrum=abs(np.fft.rfft(sample*np.hanning(len(sample))))
    peaks=sorted((np.argsort(spectrum)[-2:] * rate / len(sample)).tolist())
    assert peaks==[480,620]
    signal=float(np.sqrt(np.mean(sample**2)))
    gap=float(np.sqrt(np.mean(x[hit+int(.68*rate):hit+int(.90*rate)]**2)))
    assert gap==0 and signal>0.03
    page.locator("#seed").fill("925")
    page.locator("#apply").click()
    variant=json.loads(download("#json","var.json").read_text())
    assert variant["events"]==end["events"]
    assert download("#wav","var.wav").read_bytes()!=original.read_bytes()
    page.locator("details summary").click()
    assert page.locator("tbody tr").count()==len(variant["events"])
    page.locator("#seek").focus()
    page.keyboard.press("End")
    assert aud.evaluate("e=>e.currentTime") > end["frames"]/rate - 0.03
    assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
    hosts = {urlparse(u).hostname for u in requested if u.startswith(("http:","https:"))}
    assert hosts == {"127.0.0.1"} and not errors
    report.update(http_hosts=sorted(hosts),errors=errors,
                  successful_407_hunts=[1,2,3],all_trunks_busy_090_pulses=10,
                  subscriber_busy_090_pulses=pulses,terminal_busy_peaks_hz=peaks,
                  busy_tone_rms=signal,busy_gap_rms=gap,rerender_seed_preserves_events=True,
                  keyboard_seek_end=True,numbered_event_rows=len(variant["events"]))
    b.close()
print(json.dumps(report,indent=2))
