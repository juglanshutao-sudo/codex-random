"""Pinned candidate, real Chromium through Playwright. Temp local profile, no repo writes."""
import argparse
import json
import os
import tempfile
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect
KEY = "oven-tide.records.v1"
CHANGE = """({shift, expected, actions}) => OvenProgress.open().then(async db => {
   try { return await OvenProgress.write(db, {shift, expected, actions}); } finally { db.close(); }
})"""
READ = """() => OvenProgress.open().then(async db => {
   try { return (await OvenProgress.read(db)).record; } finally { db.close(); }
})"""
PIN = "bdbfa1c7bd524cb49306d6089b9eaf9ad638ff39"

def play(src, out):
    events = []
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=src)) as server, tempfile.TemporaryDirectory() as profile, sync_playwright() as pw:
        url = f"http://127.0.0.1:{server.server_port}/"
        Thread(target=server.serve_forever, daemon=True).start()
        def launch():
            options = {"args": ["--no-sandbox", "--disable-dev-shm-usage"]}
            if os.getenv("CHROMIUM"): options["executable_path"] = os.environ["CHROMIUM"]
            context = pw.chromium.launch_persistent_context(profile, **options)
            context.add_init_script("Object.defineProperty(navigator,'locks',{value:undefined})")
            context.route("**/*",lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
            return context
        def load(ctx):
            page = ctx.new_page()
            page.goto(url)
            expect(page.locator("body")).not_to_have_attribute("aria-busy","true")
            expect(page.locator("#folio")).to_contain_text(" / 03")
            return page
        def select(page,index):
            page.locator("#shift").select_option(str(index))
            expect(page.locator("body")).not_to_have_attribute("aria-busy","true")
            expect(page.locator("#folio")).to_have_text(f"SHIFT 0{index+1} / 03")
        def mutate(page, selector):
            page.locator(selector).click()
            expect(page.locator("body")).not_to_have_attribute("aria-busy","true")
        def export(page):
            page.locator("#records").click()
            with page.expect_download() as downloading: page.locator("#exportReplay").click()
            record=json.loads(downloading.value.path().read_text())
            page.locator("#closeArchive").click()
            return record
        def arm(page, shift, expected, actions):
            page.evaluate("""([key,spec,expression]) => {
              window.statusOven = null;
              const b = new BroadcastChannel(key);
              b.onmessage = async () => {
                const mutate = eval(expression);
                try {window.statusOven = await mutate(spec);} catch (e) {window.statusOven = {error:String(e)};} finally {b.close();}
              };
            }""",["independent-oven",dict(shift=shift,expected=expected,actions=actions),CHANGE])
        def fire(page,*others):
            page.evaluate("""() => { const bc = new BroadcastChannel("independent-oven"); bc.postMessage(1); bc.close(); }""")
            for tab in others: tab.wait_for_function("window.statusOven !== null")
            return [tab.evaluate("window.statusOven") for tab in others]

        try:
            ctx=launch()
            legacy=' { "paths" : [["load:0"],[],[]], "id":0, "v":1 } '
            a=load(ctx)
            a.evaluate("([k,v]) => localStorage.setItem(k,v)",[KEY,legacy]); a=load(ctx)
            b=load(ctx); fire_tab=load(ctx)
            select(b,1)
            assert b.evaluate("k=>localStorage.getItem(k)",KEY)==legacy
            assert export(a)["actions"]==["load:0"]
            assert a.evaluate("Boolean(navigator.locks)") is False
            events.append({"legacy_verbatim_roundtrip":True})
            arm(a,0,["load:0"],["load:0","wait"])
            arm(b,1,[],["load:2"])
            results=fire(fire_tab,a,b)
            assert all(x.get("changed") for x in results),results
            assert load(ctx).evaluate(READ)["paths"]==[["load:0","wait"],["load:2"],[]]
            events.append({"cross_shift_without_lock":results})
            arm(a,0,["load:0","wait"],["load:0","wait","wait"])
            arm(b,0,["load:0","wait"],["load:0"])
            results=fire(fire_tab,a,b)
            assert sorted(x.get("changed") for x in results)==[False,True],results
            won=next(x["record"] for x in results if x["changed"])
            assert load(ctx).evaluate(READ)==won
            events.append({"same_shift_one_commit":results})
            c=load(ctx);select(c,0)
            mutate(c,"#undo")
            assert export(c)["actions"]==won["paths"][0][:-1]
            d=load(ctx);select(d,1)
            d.locator("#records").click()
            rec={"format":"oven-tide","version":1,"id":2,"actions":["load:0","heat:180"]}
            d.locator("#importReplay").set_input_files({"name":"qa.json","mimeType":"application/json","buffer":json.dumps(rec).encode()})
            expect(d.locator("#fileFeedback")).to_contain_text("已打开")
            d.locator("#nextStep").click();d.locator("#nextStep").click()
            d.locator("#branch").click()
            d.get_by_role("button",name="确认接班",exact=True).click()
            expect(d.locator("body")).not_to_have_attribute("aria-busy","true")
            assert export(d)["actions"]==rec["actions"]
            select(d,1);d.locator("#reset").click();d.get_by_role("button",name="重开",exact=True).click()
            expect(d.locator("body")).not_to_have_attribute("aria-busy","true")
            expected=[won["paths"][0][:-1],[],rec["actions"]]
            assert d.evaluate(READ)["paths"]==expected
            d.evaluate("k=>localStorage.setItem(k,'not a valid mirror')",KEY)
            ctx.close();ctx=launch();p=load(ctx)
            got=[]
            for i in range(3):select(p,i);got.append(export(p)["actions"])
            assert got==expected,(got,expected)
            events.append({"undo_import_reset_and_persistent_profile_restart":got,
                "user_agent":p.evaluate("navigator.userAgent"),"corrupt_mirror_ignored":True})
            ctx.close()
        finally:
            server.shutdown()
            out.write_text(json.dumps({"subject":PIN,"events":events},ensure_ascii=False,indent=2))
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path);parser.add_argument("receipt",type=Path)
    a=parser.parse_args();play(a.source.resolve(),a.receipt.resolve())
