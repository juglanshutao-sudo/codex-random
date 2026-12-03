"""Re-test V1's seek failure on HTTP 200 and HTTP 206, using the release entry point."""
from pathlib import Path
from threading import Thread
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request,urlopen
import socket, time
from aiohttp import web
from playwright.sync_api import sync_playwright
ROOT=next(Path(__file__).resolve().parents[6].glob("comma-tide--*"))
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
def exercise(browser,url,width,label):
    with urlopen(Request(url+"audio/comma-tide.flac",headers={"Range":"bytes=1-9"})) as probe:
        length=probe.headers["Content-Length"]; print(label,"raw Range probe",probe.status,length)
        assert probe.status==({"standard":200,"Range":206}[label])
    page=browser.new_page(viewport={"width":width,"height":850})
    page.set_default_timeout(6000)
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url+"index.html")
    def view():
        return page.evaluate("({t:current.currentTime,paused:current.paused,ready:current.readyState,inpoint:current.seekable.start(0),outpoint:current.seekable.end(0),section:document.querySelector('#cue').textContent, label:document.querySelector('#error').textContent})")
    for num,when in [(1,20.80),(3,36.06),(0,11.28),(2,31.76)]:
        tick=time.monotonic();page.locator("#jumps button").nth(num).click()
        page.wait_for_timeout(600)
        obs=view();elapsed=time.monotonic()-tick
        print(label,"requested",when,"after",round(elapsed,3),obs)
        assert when<=obs["t"]<=when+1.2 and not obs["paused"] and not obs["label"]
    for name in ("漂移簧管","弦与敲壳","回归簧管","合奏"):
        before=view()["t"];page.get_by_role("button",name=name,exact=True).click()
        page.wait_for_function("!current.paused && !document.querySelector('#error').textContent")
        after=view()["t"]; print(label,name,round(after-before,3),page.locator('[data-track][aria-pressed=true]').inner_text())
        assert abs(after-before)<.8
    page.get_by_role("button",name="暂停",exact=True).click()
    page.get_by_role("slider").focus();page.keyboard.press("End")
    page.wait_for_function("current.paused && Math.abs(current.currentTime-43.96)<.01")
    page.get_by_role("button",name="重播",exact=True).click()
    page.wait_for_function("!current.paused && current.currentTime<1")
    page.locator("#jumps button").nth(0).click();page.locator("#jumps button").nth(3).click()
    page.wait_for_function("!current.paused && current.currentTime>=36.06 && current.currentTime<37.5")
    assert page.evaluate("document.documentElement.scrollWidth")==width and not errors
    print(label,width,"end/replay and rapid latest click passed; errors",errors)
    page.close()
with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT))) as plain, sync_playwright() as pw:
    Thread(target=plain.serve_forever,daemon=True).start()
    sock=socket.socket();sock.bind(("127.0.0.1",0));sock.listen()
    port=sock.getsockname()[1]
    app=web.Application();app.router.add_static("/",ROOT)
    Thread(target=lambda:web.run_app(app,sock=sock,handle_signals=False,print=None),daemon=True).start()
    b=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage"])
    print("Chromium",b.version)
    exercise(b,f"http://127.0.0.1:{plain.server_port}/",390,"standard")
    exercise(b,f"http://127.0.0.1:{port}/",1280,"Range")
    b.close();plain.shutdown()
# Use an independent spectral/PCM check already used in the first review.
source=(Path(__file__).parent/"check.py").read_text()
import subprocess,numpy as np
from scipy.signal import periodogram
exec(source[source.index("def pcm("):])
