"""Start a local HTTP server, exercise the install-free app, and verify downloaded audio."""
import array
import functools
import hashlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import struct
import threading
import wave
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence" / "v3"

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

def fixture(rate, ch, seconds):
    mem = io.BytesIO()
    with wave.open(mem, "wb") as f:
        f.setparams((ch, 2, rate, 0, "NONE", "PCM"))
        data = array.array("h", (int(9000 * math.sin(2*math.pi*(220 + 110*c)*i/rate))
                                 for i in range(round(rate*seconds)) for c in range(ch)))
        if os.sys.byteorder != "little":
            data.byteswap()
        f.writeframes(data.tobytes())
    return mem.getvalue()

# Instrument the real source-to-destination connection with a unity analyser.
PROBE = """
window.probe={};
const connect=AudioNode.prototype.connect, start=AudioBufferSourceNode.prototype.start;
AudioNode.prototype.connect=function(target,...options){
 if(this instanceof AudioBufferSourceNode && target===this.context.destination){
   const a=this.context.createAnalyser();a.fftSize=2048;
   connect.call(this,a);connect.call(a,target);
   window.probe.analyser=a;window.probe.context=this.context;
   return target;
 }
 return connect.call(this,target,...options);
};
AudioBufferSourceNode.prototype.start=function(...args){
 const samples=this.buffer.getChannelData(0),bytes=new Uint8Array(samples.length*2),v=new DataView(bytes.buffer);
 for(let i=0;i<samples.length;i++)v.setInt16(i*2,Math.round(samples[i]*32767),true);
 window.probe.buffer=this.buffer;
 window.probe.last={frames:samples.length,rate:this.buffer.sampleRate,offsetSeconds:args[1]||0};
 const record=window.probe.last;
 crypto.subtle.digest('SHA-256',bytes).then(result=>record.hash=Array.from(new Uint8Array(result),i=>i.toString(16).padStart(2,'0')).join(''));
 return start.apply(this,args);
};
window.windowLevel=()=>{
 const a=window.probe.analyser;if(!a)return 0;
 const d=new Float32Array(a.fftSize);a.getFloatTimeDomainData(d);
 return Math.max(...d.map(Math.abs));
};
"""

def ready(page):
    page.locator("#play:enabled").wait_for(timeout=30000)
    page.wait_for_function("document.querySelector('#transport-state').textContent !== '计算中'")
def select(page, gen):
    page.locator(f"[data-gen='{gen}']").click()
def no_overflow(page):
    return page.evaluate("document.documentElement.scrollWidth===window.innerWidth")
def shot(page, name):
    page.screenshot(path=str(OUT / name), full_page=True, animations="disabled")

def compare_at_common_time(page, programme_file):
    select(page,0)
    slider=page.locator("#seek")
    slider.focus();slider.press("Home")
    page.locator("#play").click()
    page.wait_for_function("Number(document.querySelector('#elapsed').textContent)>=1.01")
    before=float(page.locator("#elapsed").inner_text())
    select(page,4)
    page.wait_for_function("window.probe.last?.frames===104800 && window.windowLevel()>.0003")
    after=page.evaluate("window.probe.last.offsetSeconds")
    assert before-.04 <= after < before+.4,(before,after)
    page.locator("#play").click()
    paused=float(page.locator("#elapsed").inner_text())
    select(page,8)
    assert float(page.locator("#elapsed").inner_text())==paused
    # Click the same place in the score as the second, open vowel.
    box=slider.bounding_box()
    slider.click(position={"x":round(8+(box["width"]-16)*1.98/6.55),"y":round(box["height"]/2)})
    anchor=float(page.locator("#elapsed").inner_text())
    assert 1.85<anchor<2.13,anchor
    page.locator("#compare").click()
    page.wait_for_function("document.querySelector('#transport-state').textContent==='对听 · 原声' && window.windowLevel()>.001")
    a_peak=page.evaluate("window.windowLevel()")
    pcm=page.evaluate("Array.from(window.probe.buffer.getChannelData(0),s=>Math.round(32767*s)||0)")
    page.wait_for_function("document.querySelector('#transport-state').textContent==='对听 · 第 8 代' && window.windowLevel()>.001")
    b_peak=page.evaluate("window.windowLevel()")
    shot(page,"desktop-same-position.png")
    page.wait_for_function("document.querySelector('#transport-state').textContent==='对听结束'")
    assert float(page.locator("#elapsed").inner_text())==anchor
    with wave.open(str(programme_file),"rb") as f:
        wet8_start=72800+83679+104800+3*5600
        i=round(anchor*16000)
        f.setpos(i);dry=struct.unpack("<12800h",f.readframes(12800))
        f.setpos(wet8_start+i);wet=struct.unpack("<12800h",f.readframes(12800))
    assert len(pcm)==28480 and all(s==0 for s in pcm[12800:15680])
    errors=[]
    for chunk,reference in [(pcm[:12800],dry),(pcm[15680:],wet)]:
        errors.append(max(abs(sample-min(1,j/96,(12799-j)/96)*reference[j]) for j,sample in enumerate(chunk)))
    assert max(errors)<1.01,errors
    with wave.open(str(OUT/"same-vowel-ab.wav"),"wb") as f:
        f.setparams((1,2,16000,0,"NONE","PCM"));f.writeframes(struct.pack("<28480h",*pcm))
    slider.click(position={"x":round(box["width"]*.84),"y":round(box["height"]/2)})
    tail=float(page.locator("#elapsed").inner_text())
    assert 4.55<tail<6.4
    page.locator("#compare").click()
    page.wait_for_function("window.probe.last?.frames===28480 && document.querySelector('#transport-state').textContent==='对听 · 原声'")
    assert page.evaluate("window.probe.buffer.getChannelData(0).slice(0,12800).every(v=>v===0)")
    page.locator("#compare").click()
    page.locator("#play").click()
    select(page,0)
    assert page.locator("#transport-state").inner_text()=="到达本代末尾"
    assert page.locator("#elapsed").inner_text()=="4.55"
    return dict(beforeLiveChangeSeconds=before,newBufferStartSeconds=after,pausedAcrossGenerations=paused,
                comparedFromSeconds=anchor,windowFrames=12800,gapFrames=2880,outputPeaks=[a_peak,b_peak],
                dryWetMaxPcmLsbErrors=errors,tailAnchorSeconds=tail,originalTailIsZero=True,
                crossingShorterEnd="stopped at 4.55 s without replay")

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    errors=[]
    try:
        with sync_playwright() as pw:
            executable=os.environ.get("CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome")
            browser=pw.chromium.launch(executable_path=executable,args=["--no-sandbox"])
            tab=browser.new_page(viewport={"width":1280,"height":900},device_scale_factor=1)
            tab.add_init_script(PROBE)
            tab.on("pageerror",lambda error: errors.append(str(error)))
            tab.goto(url); ready(tab)
            assert no_overflow(tab)
            shot(tab,"desktop-original.png")
            tab.locator("#play").focus()
            tab.keyboard.press("Space")
            records={}
            for gen in [0,1,4,8]:
                if gen:select(tab,gen)
                tab.wait_for_function("window.probe.last?.hash && window.windowLevel()>.0003")
                record=tab.evaluate("({...window.probe.last, observedOutputPeak:window.windowLevel(),audioContext:window.probe.context.state})")
                assert record["audioContext"]=="running" and record["rate"]==16000
                records[str(gen)]=record
            tab.locator("#play").click()
            assert "继续试听"==tab.locator("#play-label").inner_text()
            tab.locator("#play").click()
            tab.wait_for_function("document.querySelector('#transport-state').textContent==='播放中' && window.windowLevel()>0")
            tab.locator("#play").click()
            shot(tab,"desktop-generation-8.png")
            with tab.expect_download() as d:
                tab.locator("#download").click()
            file=OUT/"stair-programme.wav";d.value.save_as(file)
            with wave.open(str(file),"rb") as wav:
                assert (wav.getframerate(),wav.getnchannels(),wav.getsampwidth())==(16000,1,2)
                n=wav.getnframes()
                for gen in [0,1,4,8]:
                    rec=records[str(gen)];data=wav.readframes(rec["frames"])
                    assert hashlib.sha256(data).hexdigest()==rec["hash"]
                    if gen!=8:assert wav.readframes(5600)==bytes(11200)
                assert wav.readframes(1)==b""
            comparison=compare_at_common_time(tab,file)
            tab.locator("#room").select_option("cistern");ready(tab)
            tab.locator("#local").set_input_files({"name":"duet.wav","mimeType":"audio/wav","buffer":fixture(22050,2,.9)})
            tab.wait_for_function("document.querySelector('#source-name').textContent==='duet.wav'");ready(tab)
            assert '0.90' in tab.locator('#source-desc').inner_text()
            select(tab,0);tab.locator("#play").click()
            tab.wait_for_function("window.probe.last?.frames===14400 && window.windowLevel()>.0001")
            tab.wait_for_function("document.querySelector('#transport-state').textContent==='播放结束'",timeout=6000)
            tab.locator("#local").set_input_files({"name":"bad.wav","mimeType":"audio/wav","buffer":b'bad'})
            tab.wait_for_function("document.querySelector('#status').dataset.error==='true'")
            assert tab.locator("#source-name").inner_text()=="duet.wav"
            tab.locator("#reset").click()
            tab.wait_for_function("document.querySelector('#source-name').textContent==='《门里》'");ready(tab)
            mobile=browser.new_page(viewport={"width":375,"height":812},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion="reduce")
            mobile.goto(url);ready(mobile)
            mobile.locator("#room").select_option("booth");ready(mobile)
            select(mobile,4);mobile.locator("#play").click();mobile.wait_for_timeout(530)
            assert no_overflow(mobile) and mobile.locator("#cursor").is_hidden()
            shot(mobile,"mobile-generation-4.png")
            mobile.locator("#compare").click()
            mobile.wait_for_function("document.querySelector('#transport-state').textContent==='对听 · 原声'")
            assert no_overflow(mobile)
            shot(mobile,"mobile-same-position.png")
            assert not errors,errors
            report={"browser":browser.version,"desktop":"1280 × 900","mobile":"375 × 812",
                    "samePositionComparison":comparison,"playbackInChromium":records,"programmeFrames":n,"pcmComparison":"SHA-256 of every decoded PCM section matches the quantized samples started by the actual browser source node; gaps are zero",
                    "workflow":["keyboard play","live generation changes","pause and resume","download and parse","different room","stereo 22.05 kHz import, downmix and resample","natural end","invalid WAV preserves active source","restore original","narrow viewport and reduced-motion playback"],"pageErrors":errors}
            (OUT/"browser.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
            print(json.dumps(report,ensure_ascii=False))
            browser.close()
    finally:
        server.shutdown();server.server_close()

if __name__=="__main__":
    main()
