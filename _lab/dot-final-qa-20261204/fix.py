"""Real Chromium two-tab red/green acceptance for Kiln Shelf and Latch Garden."""
import argparse
import json
import os
import threading
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from urllib.parse import urljoin

KILN = "kilnshelf-cedar-p15-v1"
LATCH = "latch-garden-book-v1"
KEY = {"U":"ArrowUp", "D":"ArrowDown", "L":"ArrowLeft", "R":"ArrowRight"}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@contextmanager
def served(root):
    assert (root / "index.html").is_file(), root
    with ThreadingHTTPServer(("127.0.0.1", 0),partial(Quiet,directory=str(root))) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/index.html"
        finally:
            server.shutdown()
            thread.join()


@contextmanager
def offline_package(root):
    path=root/"downloads"/"kiln-shelf-offline.zip"
    with ZipFile(path) as archive, TemporaryDirectory() as tmp:
        assert set(archive.namelist())=={"Kiln-Shelf.html","START.txt","LICENSE"}
        # Serve the single HTML under the common test route. Do not make any
        # checkout assets available to the offline copy.
        target=Path(tmp)
        (target/"index.html").write_bytes(archive.read("Kiln-Shelf.html"))
        with served(target) as url:
            yield url


def load(ctx,url,ready,errors):
    page=ctx.new_page()
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto(url,wait_until="load")
    page.locator(ready).wait_for(state="visible")
    return page


def raw(p,key):
    return p.evaluate("key => localStorage.getItem(key)",key)


def saved(p,key):
    return json.loads(raw(p,key))


def walk(page,route):
    for direction in route:
        page.keyboard.press(KEY[direction])


def kiln(ctx,url,fixed,errors):
    a,b=[load(ctx,url,'[data-cell="0"]',errors) for _ in range(2)]
    assert raw(a,KILN) is None
    for cell,action in [(0,"turn"),(4,"flip"),(7,"flip")]:
        a.locator(f'[data-cell="{cell}"]').click()
        a.locator("#"+action).click()
    assert a.locator("#matched").inner_text()=="6/6"
    assert a.locator(".stars .on").count()==3
    done=saved(a,KILN)
    assert done["best"][0]==3 and len(done["journals"][0]["history"])==3
    b.locator('[data-trace="1"]').click()
    assert b.locator(".edge.traced").count()==3
    assert saved(b,KILN)==done, "opening trace must be read-only"
    b.locator('[data-locate="3"]').click()
    assert b.locator("#selected").inner_text().startswith("A2")
    assert b.locator("#moves").inner_text()=="0"
    after=saved(b,KILN)
    assert after["best"][0]==(3 if fixed else None),after
    assert len(after["journals"][0]["history"])==(3 if fixed else 0),after
    c=load(ctx,url,'[data-cell="0"]',errors)
    assert c.locator("#moves").inner_text()==("3" if fixed else "0")
    if fixed:
        a.locator("[data-next]").click()
        a.locator('[data-cell="0"]').click()
        a.locator("#turn").click()
        moved=saved(a,KILN)
        assert moved["shelf"]==1 and len(moved["journals"][1]["history"])==1
        b.locator('[data-cell="4"]').click()
        untouched=saved(b,KILN)
        assert untouched["shelf"]==1 and untouched["journals"][1]==moved["journals"][1]
        assert untouched["best"][0]==3 and len(untouched["journals"][0]["history"])==3
        b.locator("#collection").click()
        b.locator('[data-shelf="1"]').click()
        assert b.locator("#moves").inner_text()=="1"
        b.locator("#undo").click()
        b.reload(wait_until="load")
        assert b.locator("#moves").inner_text()=="0" and saved(b,KILN)["best"][0]==3
        b.locator("#collection").click()
        b.locator('[data-shelf="0"]').click()
        assert b.locator("#moves").inner_text()=="3"
        b.locator("#reset").click()
        assert b.locator("#moves").inner_text()=="0" and saved(b,KILN)["best"][0]==3
        b.evaluate("""key => localStorage.setItem(key,JSON.stringify({
          version:1,shelf:0,selected:0,history:[[0,'turn']],best:[null,null,null,null,null,null]
        }))""",KILN)
        b.reload(wait_until="load")
        assert b.locator("#moves").inner_text()=="1"
        b.locator('[data-cell="3"]').click()
        assert saved(b,KILN)["version"]==2 and saved(b,KILN)["journals"][0]["history"]==[[0,"turn"]]
    return {"after_stale_locate_best":after["best"][0],
            "after_stale_locate_moves":len(after["journals"][0]["history"]),
            "extra_controls_checked":fixed}


def latch(ctx,url,fixed,errors):
    a,b=[load(ctx,url,"#board",errors) for _ in range(2)]
    for p in (a,b):
        p.locator("#trail .stop").first.wait_for(state="visible")
    walk(a,"U")
    assert raw(a,LATCH) is None, "wall move must not write"
    walk(a,"LUULURURRDDRRR")
    assert a.locator(".clear-count strong").all_text_contents()==["14","14"]
    b.locator("#board").focus()
    walk(b,"L")
    after=saved(b,LATCH)
    assert after["route"]=="L"
    assert after["best"][0]==("LUULURURRDDRRR" if fixed else None),after
    c=load(ctx,url,"#board",errors)
    assert c.locator("#trail .stop").nth(1).is_enabled()==fixed
    assert c.locator("#steps").inner_text()=="01"
    if fixed:
        a.locator("#forward").click()
        assert saved(a,LATCH)["stage"]==1
        walk(a,"L")
        active=saved(a,LATCH)
        assert active["route"]=="L",active
        walk(b,"UULRLRLURURRDDRRR")
        assert b.locator(".clear-count strong").all_text_contents()==["18","14"]
        assert saved(b,LATCH)==active, "stale different chamber must not replace active route"
        before=raw(b,LATCH)
        b.locator("#study").click()
        for n in ["4","6","8","18"]:
            b.locator("#next-stop").click()
            assert b.locator("#study-range").input_value()==n
        b.locator("#leave-study").click()
        assert raw(b,LATCH)==before
        c.reload(wait_until="load")
        # innerText honors .eyebrow{text-transform:uppercase}; verify actual DOM
        # data plus current trail selection instead of the presentation casing.
        chapter=c.locator("#chapter").text_content()
        assert chapter=="Chamber 02 / 06", (chapter,saved(c,LATCH),active)
        assert c.locator("#trail .stop").nth(1).get_attribute("aria-current")=="step"
        assert c.locator("#steps").inner_text()==str(len(active["route"])).zfill(2)
        c.locator("#trail .stop").first.click()
        assert saved(c,LATCH)["stage"]==0 and saved(c,LATCH)["route"]==""
        walk(c,"L")
        c.keyboard.press("z")
        assert saved(c,LATCH)["route"]=="" and len(saved(c,LATCH)["best"][0])==14
    return {"after_stale_move_best":after["best"][0],
            "after_stale_move_active":after["route"],"extra_controls_checked":fixed}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope",choices=("all","kiln","latch","kiln-offline"),default="all")
    parser.add_argument("--kiln-base",type=Path)
    parser.add_argument("--kiln-fix",type=Path)
    parser.add_argument("--latch-base",type=Path)
    parser.add_argument("--latch-fix",type=Path)
    args=parser.parse_args()
    cases=(("kiln_base",args.kiln_base,kiln,False,False),
           ("kiln_fix",args.kiln_fix,kiln,True,False),
           ("latch_base",args.latch_base,latch,False,False),
           ("latch_fix",args.latch_fix,latch,True,False))
    if args.scope=="kiln-offline":
        cases=(("kiln_offline_base",args.kiln_base,kiln,False,True),
               ("kiln_offline_fix",args.kiln_fix,kiln,True,True))
    else:
        cases=[case for case in cases if args.scope=="all" or case[0].startswith(args.scope+"_")]
    if any(case[1] is None for case in cases):
        parser.error("provide baseline and candidate root for each selected scope")
    from playwright.sync_api import sync_playwright
    opts={"headless":True}
    if os.environ.get("CHROMIUM"):
        opts["executable_path"]=os.environ["CHROMIUM"]
    with sync_playwright() as p:
        browser=p.chromium.launch(**opts)
        result={"chromium":browser.version}
        print("Chromium "+browser.version,flush=True)
        try:
            for label,root,check,fixed,offline in cases:
                print("Running "+label,flush=True)
                with (offline_package(root) if offline else served(root)) as url:
                    ctx=browser.new_context(viewport={"width":1440,"height":900},reduced_motion="reduce")
                    try:
                        errors=[]
                        unexpected=[]
                        if offline:
                            def isolate(route):
                                request=route.request
                                if request.url==url:
                                    route.continue_()
                                elif request.url==urljoin(url,"/favicon.ico"):
                                    route.abort()  # Chromium's optional automatic icon probe.
                                else:
                                    unexpected.append(request.url)
                                    route.abort()
                            ctx.route("**/*",isolate)
                        result[label]=check(ctx,url,fixed,errors)
                        assert not errors,errors
                        assert not unexpected,unexpected
                        if offline: result[label]["no_asset_requests"]=True
                        print("PASS "+label+" "+json.dumps(result[label],sort_keys=True),flush=True)
                    finally:
                        ctx.close()
            print(json.dumps(result,indent=2))
        finally:
            browser.close()


if __name__=="__main__":
    main()
