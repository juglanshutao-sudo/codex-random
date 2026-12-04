"""Read-only deterministic Chromium probes for a pinned, local checkout."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import hashlib
import json
import os
import struct
import sys
import wave
import zlib
from playwright.sync_api import expect, sync_playwright

SAVE = "oven-tide.records.v1"

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_GET(self):
        if self.path != "/__qa_wave3":
            return super().do_GET()
        body=b"<!doctype html><meta charset=utf-8><title>Local decoder probe</title>"
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

@contextmanager
def serve(root):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=root)) as srv:
        t = Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            yield f"http://127.0.0.1:{srv.server_port}/"
        finally:
            srv.shutdown()
            t.join()

def secure_context(browser, url, **options):
    ctx = browser.new_context(**options)
    external, errors = [], []
    def guard(route):
        address = route.request.url
        if address.startswith((url, "blob:"+url)):
            route.continue_()
        else:
            external.append(address)
            route.abort()
    ctx.route("**/*", guard)
    ctx.on("page", lambda p: p.on("pageerror", lambda e: errors.append(str(e))))
    for p in ctx.pages:
        p.on("pageerror", lambda e: errors.append(str(e)))
    return ctx, external, errors

def report(out, name, values):
    (out/name).write_text(json.dumps(values, ensure_ascii=False, indent=2)+"\n")

def oven(browser, url, src, out):
    ctx, external, errors = secure_context(browser, url, viewport={"width": 1250, "height": 920})
    a, b = ctx.new_page(), ctx.new_page()
    for page in (a,b):
        page.goto(url)
        expect(page.locator("#time")).to_have_text("06:00")
    get = lambda p: p.evaluate("(key) => JSON.parse(localStorage.getItem(key))", SAVE)
    a.locator('[data-action="load:0"]').click()
    expect(a.locator("#time")).to_have_text("06:05")
    expected = get(a)["paths"][0]
    assert expected == ["load:0"], expected
    a.screenshot(path=out/"oven-a-progress.png")
    b.locator("#shift").select_option("1")  # navigation, not a move or reset
    expect(b.locator("#time")).to_have_text("07:20")
    after_nav = get(b)
    b.locator('[data-action="load:0"]').click()
    expect(b.locator("#time")).to_have_text("07:25")
    after_move = get(b)
    c = ctx.new_page()
    c.goto(url)
    c.locator("#shift").select_option("0")
    c.screenshot(path=out/"oven-c-reread.png")
    observed_time = c.locator("#time").inner_text()
    report(out,"oven-stale-receipt.json",{"expected_morning":expected,"after_navigation":after_nav,
           "after_disjoint_move":after_move,"fresh_morning_time":observed_time,
           "external":external,"page_errors":errors,"chromium":browser.version})
    assert not external and not errors, (external,errors)
    assert after_nav["paths"][0] == expected, ("navigation erased saved morning",after_nav)
    assert after_move["paths"][0] == expected and after_move["paths"][1] == ["load:0"], after_move
    assert observed_time == "06:05", observed_time

W,H=320,256
COLORS=((232,38,70),(34,210,83),(37,56,224),(215,179,33))
def png_fixture():
    def chunk(tag, body):
        return struct.pack(">I",len(body))+tag+body+struct.pack(">I",zlib.crc32(tag+body))
    data=b"".join(b"\x00"+bytes(COLORS[y//64])*W for y in range(H))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",W,H,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(data))+chunk(b"IEND",b"")

def slowpost(browser,url,src,out):
    ctx, external, errors = secure_context(browser, url, viewport={"width":1280,"height":930})
    page=ctx.new_page()
    page.goto(url)
    expect(page.get_by_role("heading",name="发信工作台")).to_be_visible()
    page.locator("#guide-open").press("Enter")
    expect(page.get_by_role("dialog",name="使用手册")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_be_hidden()
    with page.expect_file_chooser() as chosen:
        page.locator("#choose-image").click()
    chosen.value.set_files({"name":"bands.png","mimeType":"image/png","buffer":png_fixture()})
    expect(page.locator("#card-cn")).to_have_text("bands", timeout=15000)
    with page.expect_download(timeout=40000) as sent:
        page.locator("#export-audio").click()
    wav=out/"bands.wav"
    sent.value.save_as(wav)
    with wave.open(str(wav)) as f:
        n, rate, nch, depth=f.getnframes(), f.getframerate(), f.getnchannels(), f.getsampwidth()
    assert (rate,nch,depth)==(22050,1,2) and abs(n/rate-115.200176)<0.005,(rate,nch,depth,n/rate)
    mobile, m_external, m_errors=secure_context(browser,url,viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    recv=mobile.new_page()
    recv.goto(url)
    recv.locator("#nav-receive").tap()
    expect(recv.locator("#page-title")).to_have_text("收信工作台")
    with recv.expect_file_chooser() as opened:
        recv.locator("#choose-wav").tap()
    opened.value.set_files(wav)
    expect(recv.locator("#status")).to_have_text("已解码",timeout=50000)
    def read_pixels():
        return recv.locator("#picture").evaluate("""c => [32,96,160,224].map(y =>
          [...c.getContext('2d').getImageData(160,y,1,1).data].slice(0,3))""")
    observed=read_pixels()
    assert all(max(abs(a-b) for a,b in zip(expected, actual)) < 12 for expected,actual in zip(COLORS,observed)), observed
    with recv.expect_download() as got:
        recv.locator("#export-image").tap()
    image=out/"received.png"
    got.value.save_as(image)
    header=image.read_bytes()[:24]
    assert header[:8]==b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",header[16:24]) == (320,256), header
    assert recv.evaluate("document.documentElement.scrollWidth <= innerWidth")
    expect(recv.locator("#mobile-trace-slot #trace-panel")).to_be_visible()
    recv.locator("#seek").press("End")
    expect(recv.locator("#line-count")).to_have_text("256 / 256")
    recv.locator("#wav-file").set_input_files({"name":"bad.wav","mimeType":"audio/wav","buffer":b"not RIFF"})
    expect(recv.locator("#notice")).to_have_attribute("data-kind","error",timeout=15000)
    expect(recv.locator("#export-image")).to_be_enabled()
    assert read_pixels()==observed
    recv.screenshot(path=out/"slowpost-mobile.png",full_page=True)
    report(out,"slowpost-receipt.json",{"chromium":browser.version,"wav_frames":n,"wav_rate":rate,
       "wav_sha256":hashlib.sha256(wav.read_bytes()).hexdigest(),"observed_rgb":observed,
       "png_dimensions":[320,256],"seek_end_lines":256,"bad_wav_preserved_image":True,
       "external":external+m_external,"page_errors":errors+m_errors})
    assert not (external+m_external+errors+m_errors),(external,m_external,errors,m_errors)

def chimes(browser,url,src,out):
    # There is no checked-in player UI. Exercise Chromium's actual native decoder
    # via a minimal private harness; this does not create a product UI.
    ctx, external, errors=secure_context(browser,url)
    page=ctx.new_page()
    page.goto(url+"__qa_wave3")
    page.set_content('<button id="play">Play WAV</button><audio id="sample" controls preload="metadata"></audio>')
    page.evaluate("""() => {
      document.querySelector('#play').onclick=()=>document.querySelector('#sample').play();
    }""")
    files=[("audio/three-doors.wav",50.6),("audio/01-palm.wav",12),
      ("audio/02-corridor.wav",18.5),("audio/03-vacancy.wav",20.1),
      ("audio/A-dry.wav",5.30696875),("audio/B-passage.wav",5.30696875),
      ("audio/C-vacancy.wav",5.30696875),("evidence/v3/latch-AB.wav",11.75)]
    receipt=[]
    for name,expected in files:
        page.locator("#sample").evaluate("(a, src) => {a.src=src; a.load()}",url+name)
        page.wait_for_function("document.querySelector('#sample').readyState>=1")
        got=page.locator("#sample").evaluate("(a) => a.duration")
        assert abs(got-expected)<0.025,(name,expected,got)
        receipt.append({"source":name,"seconds":got})
    page.locator("#sample").evaluate("(a,src) => {a.src=src; a.load()}",url+files[0][0])
    page.wait_for_function("document.querySelector('#sample').readyState>=2")
    page.locator("#sample").evaluate("(a) => {a.currentTime=49.9}")
    page.wait_for_function("document.querySelector('#sample').currentTime>=49.89 && !document.querySelector('#sample').seeking")
    page.locator("#play").click()
    page.wait_for_function("document.querySelector('#sample').ended",timeout=10000)
    page.screenshot(path=out/"chimes-native-player.png")
    report(out,"chimes-receipt.json",{"chromium":browser.version,"wav_metadata":receipt,
      "master_seek_seconds":49.9,"master_ended_after_play":True,
      "scope":"Native headless Chromium WAV milestone only; no real listening, hardware, mobile or app UI.",
      "external":external,"page_errors":errors})
    assert not (external+errors),(external,errors)

if __name__=="__main__":
    kind, folder, result=sys.argv[1:]
    src,out=Path(folder).resolve(),Path(result).resolve()
    with serve(src) as url,sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=["--no-sandbox","--disable-dev-shm-usage"])
        print(f"Chromium {browser.version}",flush=True)
        {"oven":oven,"slowpost":slowpost,"chimes":chimes}[kind](browser,url,src,out)
        browser.close()
