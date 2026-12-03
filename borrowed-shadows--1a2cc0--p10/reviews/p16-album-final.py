"""Migrate an album created by the previous app, then interleave user saves/deletes."""
import argparse
import json
import shutil
import subprocess
import tempfile
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import expect,sync_playwright

ROOT=Path(__file__).resolve().parents[1]


def site(root,revision):
    root.mkdir()
    for filename in ("index.html","optics.js","screen.js","scenery.js","theatre.css","theatre.js"):
        src=(ROOT/filename).read_bytes() if revision=="working" else subprocess.check_output(
            ["git","show",f"{revision}:{ROOT.name}/{filename}"],cwd=ROOT)
        (root/filename).write_bytes(src)


def probe(revision):
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        site(base/"old","4e7e4608")
        site(base/"new",revision)
        with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(base))) as server, sync_playwright() as p:
            Thread(target=server.serve_forever,daemon=True).start()
            browser=p.chromium.launch(executable_path=shutil.which("chromium"))
            ctx=browser.new_context()
            # The persistence transaction also works without cross-tab refresh broadcasts.
            ctx.add_init_script("window.BroadcastChannel=undefined;")
            host=f"http://127.0.0.1:{server.server_port}"
            old=ctx.new_page()
            old.goto(host+"/old/")
            old.locator("#lamp2").focus()
            old.keyboard.press("Home")
            old.locator("#capture").click()
            expect(old.locator("#count")).to_have_text("1")
            old.close()
            a,b=ctx.new_page(),ctx.new_page()
            for page in (a,b):
                page.goto(host+"/new/")
                expect(page.locator("#count")).to_have_text("1")
            a.locator("#album").click()
            a.get_by_role("button",name="回到此幕").click()
            assert a.locator("#lamp2").input_value()=="-120"
            for i,page in enumerate((a,b),start=1):
                page.locator("#acts button").nth(i).click()
                page.locator("#capture").click()
            for page in (a,b):
                page.reload()
                expect(page.locator("#count")).to_have_text("3")
            a.locator("#album").click()
            expect(a.locator(".shot")).to_have_count(3)
            stale=a.locator(".shot").filter(has_text="第一幕").get_by_role("button",name="移除").element_handle()
            # Add a second, different ticket shot after A opened its old gallery.
            b.locator("#acts button").nth(1).click()
            b.locator("#lamp0").focus()
            b.keyboard.press("End")
            b.locator("#capture").click()
            expect(b.locator("#count")).to_have_text("4")
            stale.evaluate("button=>button.click()")
            expect(a.locator("#count")).to_have_text("3")
            a.reload()
            a.locator("#album").click()
            expect(a.locator(".shot")).to_have_count(3)
            after_delete=a.locator(".shot strong").all_text_contents()
            assert sum("递票" in item for item in after_delete)==2 and sum("收灯" in item for item in after_delete)==1
            a.keyboard.press("Escape")
            # Multiple queued writes to two tabs each compete for the same remaining slots.
            a.evaluate("()=>{for(let i=0;i<7;i++)document.querySelector('#capture').click()}")
            b.evaluate("()=>{for(let i=0;i<7;i++)document.querySelector('#capture').click()}")
            expect(b.locator("#notice")).to_contain_text("已满",timeout=30000)
            for page in (a,b):
                page.reload()
                expect(page.locator("#count")).to_have_text("12")
            browser.close()
            server.shutdown()
            return dict(revision=revision,legacy_blue_restored=-120,after_two_new_saves=3,
                        remaining_after_stale_delete=after_delete,reloaded_caps=[12,12],broadcasts=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("revision",nargs="?",default="working")
    args=parser.parse_args()
    print(json.dumps(probe(args.revision),ensure_ascii=False,indent=2))
