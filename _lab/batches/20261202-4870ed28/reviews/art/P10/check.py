"""Use the published offline file as a listener via Chromium and independently analyse its FLAC."""
from pathlib import Path
import os, subprocess
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
import numpy as np
from scipy.signal import periodogram
from playwright.sync_api import sync_playwright
from aiohttp import web as serving
import socket
ROOT=Path(os.environ["ART_PROJECT"]) if "ART_PROJECT" in os.environ else next(Path(__file__).resolve().parents[6].glob("comma-tide--*"))
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage"])
    page=b.new_page(viewport={"width":390,"height":844},reduced_motion="reduce")
    errs=[]
    page.on("pageerror",lambda e:errs.append(str(e)))
    try:
        page.goto((ROOT/"index.html").as_uri())
    except Exception as exc:
        print("direct file launch:",str(exc).splitlines()[0])
    page.close()
    page=b.new_page(viewport={"width":390,"height":844},reduced_motion="reduce")
    page.on("pageerror",lambda e:errs.append(str(e)))
    with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(ROOT))) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        web=b.new_page();web.goto(f"http://127.0.0.1:{server.server_port}")
        web.wait_for_function("current.readyState===4")
        web.locator("#jumps button").nth(1).click();web.wait_for_timeout(700)
        print("stdlib HTTP, requested second cue 20.80s",web.evaluate("({time:current.currentTime,ready:current.readyState,seekable:Array.from({length:current.seekable.length},(_,i)=>[current.seekable.start(i),current.seekable.end(i)]),display:document.querySelector('#cue').textContent})"),flush=True)
        web.close();server.shutdown()
    server_app=serving.Application()
    server_app.router.add_static("/",ROOT)
    sock=socket.socket()
    sock.bind(("127.0.0.1",0));sock.listen(32)
    port=sock.getsockname()[1]
    Thread(target=lambda:serving.run_app(server_app,sock=sock,handle_signals=False,print=None),daemon=True).start()
    page.goto(f"http://127.0.0.1:{port}/index.html")
    page.wait_for_function("current.readyState===4")
    print("Range HTTP seekable",page.evaluate("Array.from({length:current.seekable.length},(_,i)=>[current.seekable.start(i),current.seekable.end(i)])"))
    for n,btn in enumerate(page.locator("#jumps button").all()):
        btn.click()
        page.wait_for_function("!current.paused && current.currentTime >= position")
        page.wait_for_timeout(350)
        obs=page.evaluate("({t:current.currentTime, cue:document.querySelector('#cue').textContent,cents:document.querySelector('#offset').textContent, src:current.currentSrc.split('/').pop()})")
        print("cue",n+1,obs,flush=True)
        assert obs["t"]>=[11.28,20.8,31.76,36.06][n]
    pause=page.get_by_role("button",name="暂停",exact=True)
    for label in ["漂移簧管","回归簧管","弦与敲壳","合奏"]:
        t0=page.evaluate("current.currentTime")
        page.get_by_role("button",name=label,exact=True).click()
        page.wait_for_function("!current.paused")
        print("switch",label,page.evaluate("current.currentSrc.split('/').pop()"),round(page.evaluate("current.currentTime")-t0,3),"s")
        assert abs(page.evaluate("current.currentTime")-t0)<.75
    pause.click(); page.wait_for_function("current.paused")
    range_el=page.get_by_role("slider")
    range_el.focus(); range_el.press("Home"); page.wait_for_function("current.currentTime < .1")
    page.get_by_role("button",name="播放",exact=True).click();page.wait_for_function("current.currentTime > .3 && !current.paused")
    print("restart via keyboard Home",page.locator("#clock").inner_text(),"width",page.evaluate("document.documentElement.scrollWidth"),"errors",errs)
    assert not errs and page.evaluate("document.documentElement.scrollWidth")==390
    b.close()
def pcm(name):
    a=subprocess.check_output(["ffmpeg","-loglevel","error","-i",str(ROOT/"audio"/(name+".flac")),"-f","s16le","-"])
    return np.frombuffer(a,dtype="<i2").astype(np.int32)
def dominant(a,sr):
    f,p=periodogram(a,fs=sr,window="hann",nfft=sr*20)
    return f[np.argmax(p)]
tracks=[pcm(n) for n in ("comma-tide","drift","mooring","weft")]
sr=int(subprocess.check_output(["ffprobe","-v","quiet","-show_entries","stream=sample_rate","-of","csv=p=0",str(ROOT/"audio/comma-tide.flac")]).strip())
print("sample rate, duration, residual",sr,len(tracks[0])/sr,np.abs(tracks[0]-sum(tracks[1:])).max())
assert np.array_equal(tracks[0],sum(tracks[1:]))
for t in [11.6,21.2,32.1,40.9]:
    cut=slice(round(t*sr),round((t+2)*sr))
    pitches=[dominant(a[cut],sr) for a in tracks[1:3]]
    print("FFT excerpt",t,"reed fundamentals",*(round(v,3) for v in pitches),"beat Hz",round(abs(pitches[0]-pitches[1]),3))
