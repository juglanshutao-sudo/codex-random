"""Exercise a short response made of the first bytes of each real FLAC.

Usage: python short_response.py PROJECT OUT [--expect blocked|leaked]
"""
import argparse, json, shutil, sys, time
from pathlib import Path
from threading import Thread
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


def run(project, out, expect, mode):
    sys.path.insert(0, str(project / "src"))
    from serve import create_server

    out.mkdir(parents=True, exist_ok=True)
    with create_server(project) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        page=browser.new_page(viewport=dict(width=1050,height=880))
        page.set_default_timeout(16000)
        page.add_init_script("""window.observed=[]; const Native=window.Audio; window.Audio=class extends Native {
          constructor(...args){super(...args); let playing;
            for (const name of ['playing','timeupdate','ended','error']) this.addEventListener(name,()=>{
              if (name==='playing' && playing===undefined) playing=performance.now();
              window.observed.push({name,position:this.currentTime, since_playing_ms:playing===undefined?null:performance.now()-playing,
              played:Array.from({length:this.played.length},(_,i)=>[this.played.start(i),this.played.end(i)])});});
          }};""")
        replies=[]
        def truncated(route):
            path=urlparse(route.request.url).path.lstrip("/")
            data=(project/path).read_bytes()
            if mode=="truncated":
                payload=data[:30000]
            else:
                prefix=b"Lavf"
                assert data.count(prefix)>=1
                payload=data.replace(prefix,b"Kavf",1)  # one byte in the encoder tag, same length and valid audio
            replies.append(dict(path=path,original_bytes=len(data),supplied_bytes=len(payload)))
            route.fulfill(body=payload,content_type="audio/flac",status=200)
        page.route("**/*.flac",truncated)
        page.goto(f"http://127.0.0.1:{server.server_port}/listen.html?order=ab&cue=4")
        actions=[]
        for label in ("B","A"):
            start=time.monotonic()
            page.locator("#play"+label).click()
            page.wait_for_function("['已播完','未能播放','失败','重试'].some(x=>document.querySelector('#status').textContent.includes(x))")
            actions.append(dict(track=label, elapsed=round(time.monotonic()-start,3),screen_status=page.locator("#status").inner_text(),gate=page.locator("#reveal").is_enabled()))
        with page.expect_download() as dl: page.locator("#save").click()
        dl.value.save_as(out/"short-export.json")
        result=dict(kind="TECH_ONLY",mode=mode,browser=browser.version,requests=replies,screen=actions,events=page.evaluate("window.observed"))
        (out/"short-response.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
        assert actions[-1]["gate"]==(expect=="leaked"), actions
        browser.close()
        server.shutdown()


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("project",type=Path);ap.add_argument("output",type=Path)
    ap.add_argument("--expect",choices=["blocked","leaked"],default="blocked")
    ap.add_argument("--mode",choices=["truncated","same-size"],default="truncated")
    args=ap.parse_args();run(args.project.resolve(),args.output.resolve(),args.expect,args.mode)
