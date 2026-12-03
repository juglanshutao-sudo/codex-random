"""Exercise CLI alias safety and keyboard actions in the running local web game."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from game import read_book
from serve import handler


def cli(work):
    output = []
    source = work / "book.json"
    original = (ROOT / "levels.json").read_bytes()
    def run(*args):
        return subprocess.run([sys.executable,"-B",str(ROOT/"score.py"),*args],capture_output=True,text=True,cwd=work)
    for alias in ("book.json","symlink.json","hardlink.json"):
        source.write_bytes(original)
        if alias == "symlink.json":
            (work/alias).symlink_to(source)
        if alias == "hardlink.json":
            os.link(source,work/alias)
        result=run("duet","A","--levels",str(source),"--save",alias)
        unchanged=source.read_bytes()==original
        reopens=run("duet","AB","--levels",str(source))
        output.append(dict(path=alias,exit=result.returncode,bytes_preserved=unchanged,
                           book_reopens=reopens.returncode==0 and "won" in reopens.stdout))
    source.write_bytes(original)
    saved=run("counter","CBD","--levels",str(source),"--save","tape.json")
    loaded=run("--load","tape.json","--levels",str(source),"--hint")
    return dict(attempts=output,distinct_export=saved.returncode==0 and loaded.returncode==0 and "下一手 D" in loaded.stdout)


def keyboard():
    from playwright.sync_api import sync_playwright, expect
    server=ThreadingHTTPServer(("127.0.0.1",0),handler(read_book()))
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    result={}
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":390,"height":844})
            page.goto(f"http://127.0.0.1:{server.server_port}")
            page.locator("#level").select_option("vigil")
            expect(page.locator("#title")).to_have_text("守夜终曲")
            def active():
                return page.evaluate("document.activeElement.dataset.site || document.activeElement.id || document.activeElement.tagName")
            for panel in ("coins","map"):
                page.locator("#restart").click()
                expect(page.locator("#beat")).to_contain_text("已演 0")
                buttons=page.locator("#"+panel+" button")
                states=[]
                for i,s in enumerate("CAAEDC"):
                    if i!=2: # second A uses the already-focused button
                        buttons.nth("ABCDE".index(s)).focus()
                    page.keyboard.press("Enter")
                    if i==2 and "已演 2" in page.locator("#beat").inner_text() and active()=="BODY":
                        states.append({"turn":3,"failed":"same Enter did not advance","focus":active()})
                        break
                    expect(page.locator("#beat")).to_contain_text("已演 "+str(i+1))
                    states.append({"turn":i+1,"input":s,"focus":active()})
                result[panel]=states
            page.locator("#level").select_option("duet")
            expect(page.locator("#title")).to_have_text("双站起拍")
            page.locator("#coins button").nth(1).focus()
            page.keyboard.press("Enter")
            expect(page.locator("#result")).to_contain_text("失手")
            result["loss_focus"]=active()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    return result


if __name__ == "__main__":
    args=argparse.ArgumentParser()
    args.add_argument("--baseline",action="store_true")
    args.add_argument("--out",type=Path,required=True)
    opts=args.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        report={"cli":cli(Path(tmp)),"keyboard":keyboard()}
    opts.out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    if not opts.baseline:
        assert all(r["exit"]==2 and r["bytes_preserved"] and r["book_reopens"] for r in report["cli"]["attempts"])
        assert report["cli"]["distinct_export"]
        for panel in ("map","coins"):
            path=report["keyboard"][panel]
            assert len(path)==6 and path[1]["focus"]=="A" and path[2]["focus"] not in ("A","BODY")
            assert path[-1]["focus"] in ("next","restart") and all(r["focus"]!="BODY" for r in path)
        assert report["keyboard"]["loss_focus"]=="undo"
