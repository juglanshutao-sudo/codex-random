"""Drive overlapping WAV/room changes and verify each final rendered pair."""
import argparse
import functools
import json
import shutil
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser import ROOT, Quiet, fixture, ready

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--report",type=Path,default=ROOT/"evidence/v2-after.json")
    args=parser.parse_args()
    server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=ROOT))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    checks=[]
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
            page=browser.new_page()
            page.add_init_script("""const read=File.prototype.arrayBuffer;
            File.prototype.arrayBuffer=async function(){if(this.name.includes('slow'))await new Promise(r=>setTimeout(r,450));return read.call(this);};""")
            page.goto(f"http://127.0.0.1:{server.server_port}/");ready(page)
            data=fixture(16000,1,8)
            def put(name,body=data):
                page.locator("#local").set_input_files(dict(name=name,mimeType="audio/wav",buffer=body))
            def settle():
                page.wait_for_timeout(620);ready(page)
            def check(note,source,room,seconds):
                got=dict(source=page.locator("#source-name").inner_text(),room=page.locator("#room").input_value(),duration=page.locator("#source-desc").inner_text())
                passed=(got["source"]==source and got["room"]==room and seconds in got["duration"])
                checks.append(dict(scenario=note,expected=[source,room,seconds],observed=got,passed=passed))
            put("eight.wav")
            page.wait_for_function("document.querySelector('#transport-state').textContent==='计算中'")
            page.locator("#room").select_option("booth");settle()
            check("room changes during worker render","eight.wav","booth","8.00")
            put("slow-eight.wav")
            for room in ("cistern","stair","booth","cistern"):
                page.locator("#room").select_option(room)
            settle();check("four room changes during file read","slow-eight.wav","cistern","8.00")
            put("single.wav");settle();check("isolated eight-second control","single.wav","cistern","8.00")
            put("bad-slow.wav",b"invalid")
            page.locator("#room").select_option("booth")
            settle();check("invalid replacement retains last valid audio and latest room","single.wav","booth","8.00")
            error=page.locator("#status").get_attribute("data-error")=="true"
            checks.append(dict(scenario="invalid replacement visibly reported",passed=error))
            put("slow-old.wav")
            put("latest.wav",fixture(16000,1,.4))
            settle();check("later replacement supersedes pending read","latest.wav","booth","0.40")
            put("slow-stale.wav");page.locator("#reset").click();settle()
            check("restore supersedes pending import","《门里》","booth","4.55")
            args.report.write_text(json.dumps(dict(chromium=browser.version,checks=checks),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            print(json.dumps(checks,ensure_ascii=False))
            browser.close()
    finally:
        server.shutdown();server.server_close()
    assert all(c["passed"] for c in checks), "See scenario failures in the report"

if __name__=="__main__":main()
