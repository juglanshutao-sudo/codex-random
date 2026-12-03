"""Compare native URL and a full-response blob against a byte-range-blind server."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1",0), partial(Quiet,directory=ROOT)) as server, sync_playwright() as p:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--autoplay-policy=no-user-gesture-required"])
    page=browser.new_page()
    page.goto(f"http://127.0.0.1:{server.server_port}/score.json")
    for blob in [False,True]:
        state=page.evaluate("""async useBlob=>{
          const url='/audio/comma-tide.flac', a=new Audio();
          a.src=useBlob?URL.createObjectURL(await (await fetch(url)).blob()):url;
          await new Promise((ok,fail)=>{a.oncanplay=ok;a.onerror=fail;});
          const ranges=Array.from({length:a.seekable.length},(_,i)=>[a.seekable.start(i),a.seekable.end(i)]);
          a.currentTime=20.8;await a.play();
          await new Promise(done=>setTimeout(done,400));a.pause();
          return {ranges,time:a.currentTime};
        }""",blob)
        print("full-response blob" if blob else "V1-style native URL","requested=20.8",state,flush=True)
        if blob: assert 20.8<=state["time"]<21.8
    browser.close()
