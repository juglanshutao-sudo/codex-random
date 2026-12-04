"""Technical WAV browser check. Loopback only; never modifies the project."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
import hashlib
import json
import os
import re
import sys
import wave
import struct

FILES = {
    "audio/three-doors.wav": (50.6, "626fa450041ffb7a7309b6534d0f600f3d66360a8a475df7577a4305863d7d8b"),
    "audio/01-palm.wav": (12, "45436a896d867f90f515d04c72f2d14814d950d331d7f5972d848338c539146d"),
    "audio/02-corridor.wav": (18.5, "3014deebb150c8eab8821f29898f8ac5822619cd143ec9cd3fa6b94cd40df694"),
    "audio/03-vacancy.wav": (20.1, "7cfa8a31512ffcd1839f2b5aa92e13df3c02ce8cab4e6b7b218392cdc8c8c2ff"),
    "audio/A-dry.wav": (5.30696875, "d93e01fa50e923ff8376299f0f0c0f8ee4230d5e161aa19315b0d1f93e25c0cb"),
    "audio/B-passage.wav": (5.30696875, "ae4cb4ea28569548a47c165eec3cd3c3a82b2d38800ab71fa9be6ce151d2dc41"),
    "audio/C-vacancy.wav": (5.30696875, "0828f38869b6d8a9dd91acb5d8130aa26a15beebe8b2ee2614fe25e9d1181044"),
    "evidence/v3/latch-AB.wav": (11.75, "76c36ed4cccbc429ed23e4cdb652db7d39c8caaada54669312a0768f7f3861e9"),
}
MASTER = "audio/three-doors.wav"
HTML = b"""<!doctype html><meta charset="utf-8"><title>Pinned WAV technical fixture</title>
<button id="play">Play WAV</button><audio id="sample" controls preload="metadata"></audio>
<script>
const media=document.getElementById('sample');
window.qaEvents=[];window.qaPlayErrors=[];
for(const e of ['loadedmetadata','canplay','playing','pause','seeking','seeked','ended','error','stalled','waiting']){
 media.addEventListener(e,()=>window.qaEvents.push({kind:e,t:media.currentTime,ready:media.readyState}));
}
document.getElementById('play').addEventListener('click',()=>media.play().catch(e=>window.qaPlayErrors.push(String(e))));
</script>"""

def bounds(value, size):
    if value is None:
        return 0, size - 1
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", value)
    if not match or not any(match.groups()):
        return None
    lo, hi = match.groups()
    if not lo:
        if not int(hi):
            return None
        return max(0, size - int(hi)), size - 1
    lo = int(lo)
    hi = min(int(hi), size - 1) if hi else size - 1
    return (lo, hi) if 0 <= lo <= hi else None

@contextmanager
def serve(root, requests):
    class Fixture(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_HEAD(self):
            self.serve_asset(False)
        def do_GET(self):
            self.serve_asset(True)
        def serve_asset(self, body):
            name = urlsplit(self.path).path.removeprefix("/")
            if name == "__qa":
                payload, ctype = HTML, "text/html; charset=utf-8"
            elif name in FILES:
                payload, ctype = (root/name).read_bytes(), "audio/wav"
            else:
                self.send_error(404)
                return
            n = len(payload)
            range_header = self.headers.get("Range") if name in FILES else None
            byte_limits = bounds(range_header, n)
            status = 416 if byte_limits is None else (206 if range_header is not None else 200)
            rec = dict(path=name, request=self.command, range=range_header, status=status,
                       client=self.headers.get("User-Agent"))
            requests.append(rec)
            self.send_response(status)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Type", ctype)
            if byte_limits is None:
                self.send_header("Content-Range", f"bytes */{n}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            lo, hi = byte_limits
            rec["slice_bytes"] = [lo, hi]
            if status == 206:
                self.send_header("Content-Range", f"bytes {lo}-{hi}/{n}")
            self.send_header("Content-Length", str(hi - lo + 1))
            self.end_headers()
            if body:
                try:
                    self.wfile.write(payload[lo:hi+1])
                except (BrokenPipeError, ConnectionResetError):
                    rec["client_aborted"] = True
    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as srv:
        thread = Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{srv.server_port}/"
        finally:
            srv.shutdown()
            thread.join()

def run_transport(url, master):
    for header, lo, hi in [
        ("bytes=0-43",0,43),
        (f"bytes={len(master)-128}-",len(master)-128,len(master)-1),
        ("bytes=-64",len(master)-64,len(master)-1),
    ]:
        with urlopen(Request(url+MASTER, headers={"Range":header, "User-Agent":"qa-positive-control"}),timeout=4) as r:
            assert r.status==206 and r.headers["Content-Range"]==f"bytes {lo}-{hi}/{len(master)}"
            assert r.headers["Accept-Ranges"]=="bytes" and int(r.headers["Content-Length"])==hi-lo+1
            assert r.read()==master[lo:hi+1]
    with urlopen(Request(url+MASTER, method="HEAD",headers={"User-Agent":"qa-positive-control"}), timeout=4) as r:
        assert r.status==200 and int(r.headers["Content-Length"])==len(master) and not r.read()
    try:
        urlopen(Request(url+MASTER,headers={"Range":f"bytes={len(master)}-","User-Agent":"qa-positive-control"}),timeout=4)
    except HTTPError as r:
        assert r.code==416 and r.headers["Content-Range"]==f"bytes */{len(master)}"
    else:
        raise AssertionError("out-of-bounds range did not fail 416")
    return {"exact_finite_range":True,"exact_open_range":True,"exact_suffix_range":True,"head":True,"out_of_bounds_416":True}

MEDIA = """a=>({
 time:a.currentTime,duration:a.duration,paused:a.paused,ended:a.ended,seeking:a.seeking,
 ready:a.readyState,network:a.networkState,error:a.error ? {code:a.error.code,message:a.error.message}:null,
 seekable:[...Array(a.seekable.length)].map((_,i)=>[a.seekable.start(i),a.seekable.end(i)]),
 buffered:[...Array(a.buffered.length)].map((_,i)=>[a.buffered.start(i),a.buffered.end(i)])
})"""
def browser_check(base, receipt, save, out):
    from playwright.sync_api import sync_playwright
    ctx = page = None
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=["--no-sandbox"])
        receipt["chromium"] = browser.version
        try:
            ctx = browser.new_context(service_workers="block", viewport={"width":900,"height":400})
            external, errors, failed = [], [], []
            receipt.update(external_attempts=external, page_errors=errors, request_failed=failed)
            def guard(route):
                if route.request.url.startswith(base):
                    route.continue_()
                else:
                    external.append(route.request.url)
                    route.abort()
            ctx.route("**/*", guard)
            page = ctx.new_page()
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.on("requestfailed", lambda req: failed.append(dict(url=req.url, error=req.failure)))
            page.goto(base+"__qa")
            audio = page.locator("#sample")
            aexpr="document.querySelector('#sample')"
            for name,(expected, _) in FILES.items():
                receipt["stage"]="metadata:" + name
                audio.evaluate("(a,src)=>{a.src=src;a.load()}",base+name)
                page.wait_for_function(f"{aexpr}.readyState>=1",timeout=7000)
                found = audio.evaluate(MEDIA)
                assert abs(found["duration"]-expected) < .025, (name,expected,found)
                receipt["metadata"].append(dict(path=name,duration=found["duration"]))
                save()
            receipt["stage"]="master-start"
            audio.evaluate("(a,src)=>{a.preload='auto';a.src=src;a.load()}",base+MASTER)
            page.wait_for_function(f"{aexpr}.readyState>=2",timeout=8000)
            page.locator("#play").click()
            page.wait_for_function(f"{aexpr}.currentTime>0.15 && !{aexpr}.paused",timeout=9000)
            receipt["master_play_started"] = audio.evaluate(MEDIA)
            audio.evaluate("a=>a.pause()")
            save()
            receipt["stage"]="master-seekable"
            page.wait_for_function(f"{aexpr}.seekable.length && {aexpr}.seekable.end({aexpr}.seekable.length-1)>=49.90",timeout=8000)
            receipt["before_seek"] = audio.evaluate(MEDIA)
            save()
            receipt["stage"]="master-seek"
            audio.evaluate("a=>a.currentTime=49.9")
            page.wait_for_function(f"Math.abs({aexpr}.currentTime-49.9)<.025 && !{aexpr}.seeking && {aexpr}.readyState>=2",timeout=12000)
            receipt["master_seek_complete"] = audio.evaluate(MEDIA)
            save()
            receipt["stage"]="master-end"
            page.locator("#play").click()
            page.wait_for_function(f"{aexpr}.ended",timeout=8000)
            receipt["master_ended"] = audio.evaluate(MEDIA)
            assert receipt["master_ended"]["ended"] and abs(receipt["master_ended"]["time"]-50.6)<.025
            assert not (errors + external + page.evaluate("window.qaPlayErrors"))
            page.screenshot(path=out/"chimes-native-player.png")
            receipt["stage"]="complete"
        finally:
            try:
                if page and page.url.startswith(base):
                    receipt["last_media_state"]=page.locator("#sample").evaluate(MEDIA, timeout=3000)
                    receipt["media_events"]=page.evaluate("window.qaEvents")
                    receipt["play_errors"]=page.evaluate("window.qaPlayErrors")
            except Exception as exc:
                receipt["diagnostic_save_error"]=str(exc)
            finally:
                save()
                browser.close()

if __name__ == "__main__":
    root, out = map(lambda x:Path(x).resolve(),sys.argv[1:3])
    mode=sys.argv[3] if len(sys.argv)>3 else "browser"
    assert mode in ("browser","transport-only")
    out.mkdir(parents=True,exist_ok=True)
    receipt = {
        "subject_commit":"2cb25abb990d5c673b575d37a2c48078cc350a00",
        "subject_tree":"cc0d14747dadb06a5c8dfa4b6ebdf01a32f212e3",
        "scope":"Technical decoding, exact transport, actual native playback. Not real hearing, perception, hardware, mobile, or custom product UI.",
        "mode":mode, "stage":"verify-input", "inputs":[], "metadata":[], "http_requests":[]
    }
    def save():
        (out/"chimes-receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
    try:
        for name,(expected,sha) in FILES.items():
            b=(root/name).read_bytes()
            assert hashlib.sha256(b).hexdigest()==sha,(name,sha)
            with wave.open(str(root/name),"rb") as f:
                assert abs(f.getnframes()/f.getframerate()-expected)<.00001
                receipt["inputs"].append(dict(path=name,sha256=sha,bytes=len(b),channels=f.getnchannels(),Hz=f.getframerate(),pcm_frames=f.getnframes()))
        receipt["stage"]="HTTP transport"
        with serve(root,receipt["http_requests"]) as base:
            receipt["transport_positive_controls"]=run_transport(base,(root/MASTER).read_bytes())
            receipt["stage"]="transport pass; browser not run"
            save()
            if mode=="browser":
                browser_check(base,receipt,save,out)
    except Exception as exc:
        receipt["error"]=str(exc)
        raise
    finally:
        save()
        print(json.dumps({"stage":receipt["stage"],"metadata":len(receipt["metadata"]),
                          "duration":receipt.get("master_ended",{}).get("time"),
                          "transport":receipt.get("transport_positive_controls"),"error":receipt.get("error")},ensure_ascii=False))
