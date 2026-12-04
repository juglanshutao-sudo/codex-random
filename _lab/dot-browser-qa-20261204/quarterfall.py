"""Quarterfall P09 actual browser regression. Requires Playwright and Chromium.

python quarterfall_browser.py --baseline /path/to/base --candidate /path/to/fix
CHROMIUM can point to an existing Chromium executable; omit for Playwright default.
Pass complete static project directories containing index.html and its modules.
"""
import argparse
import functools
import json
import os
import re
import threading
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

A = "QF1-51516353"
B = "QF1-5353435"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@contextmanager
def served(root):
    assert (root / "index.html").is_file(), root
    handler = functools.partial(Quiet, directory=str(root))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as http:
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{http.server_port}/index.html"
        finally:
            http.shutdown()
            thread.join()


def snapshot(page):
    return page.evaluate("""() => ({
      live:localStorage.getItem('quarterfall.match.v1'),
      shelf:localStorage.getItem('quarterfall.shelf.v1')})""")


def shelf_codes(page):
    return ["QF1-"+ "".join(str(x+1) for x in game["moves"])
            for game in json.loads(snapshot(page)["shelf"] or "[]")]


def new_local(page):
    page.locator("#setup").click()
    page.locator("#mode").select_option("local")
    page.locator("#newForm button").click()
    page.wait_for_function(
        """() => {const game = JSON.parse(localStorage.getItem('quarterfall.match.v1'));
        return game?.mode === 'local' && game.moves.length === 0}""")


def play(page, code):
    for turn, lane in enumerate(map(int,code[4:]), 1):
        page.get_by_role("button",name=re.compile(fr"^Drop in lane {lane} toward")).click()
        page.wait_for_function("""turn => JSON.parse(localStorage.getItem(
            'quarterfall.match.v1')).moves.length === turn""", arg=turn)
    page.wait_for_function("document.querySelector('#matchLabel').textContent === 'Match complete'")


def shelf(page):
    page.locator("#shelf").click()
    page.locator("#dialog").wait_for(state="visible")
    return page.locator("#savedGames .shelfitem").count()


def check_study(page):
    before=snapshot(page)
    page.locator("#study").click()
    page.locator("#positionSelect").select_option("cross")
    page.get_by_role("button",name="Preview lane 3",exact=True).click()
    assert page.locator("#tiltDirection").inner_text()=="Skipped"
    assert page.locator("#dropMap .four").count()==4
    page.get_by_role("button",name="Preview lane 4",exact=True).click()
    assert page.locator("#analysisTitle").inner_text()=="Draw"
    assert page.locator("#tiltMap .four").count()==8
    page.locator("#close").click()
    assert snapshot(page)==before, "discarded Study previews touched saved bytes"
    page.reload(wait_until="load")
    assert snapshot(page)==before, "reloading after Study altered stored bytes"


def scenario(browser, url, pair, fixed):
    first,second=pair
    ctx=browser.new_context(viewport={"width":1440,"height":900}, reduced_motion="reduce")
    errors=[]
    try:
        a,b=ctx.new_page(),ctx.new_page()
        for p in (a,b):
            p.on("pageerror",lambda e: errors.append(str(e)))
            p.goto(url,wait_until="load")
            new_local(p)
        # Both tabs are open on the same origin before either first completes.
        play(a,first)
        assert shelf_codes(a)==[first]
        first_save=snapshot(b)
        b_count=shelf(b)
        assert snapshot(b)==first_save, "opening stale tab shelf touched localStorage"
        b.locator("#close").click()
        play(b,second)
        expected=[second,first] if fixed else [second]
        assert b_count==(1 if fixed else 0), (pair,b_count)
        assert shelf_codes(b)==expected, (pair,shelf_codes(b))
        fresh=ctx.new_page()
        fresh.on("pageerror",lambda e: errors.append(str(e)))
        fresh.goto(url,wait_until="load")
        assert shelf(fresh)==len(expected)
        assert fresh.locator("#shareCode").input_value()==second
        # Shelf item displays an actual playable recording. Inspect each via scrub length.
        if fixed:
            fresh.locator("#savedGames .shelfitem").nth(1).click()
            assert fresh.locator("#scrubLabel").inner_text()==f"Move {len(first)-4} / {len(first)-4}"
            assert shelf_codes(fresh)==expected
            fresh.locator("#returnLive").click()
        else:
            fresh.locator("#close").click()
        check_study(fresh)
        assert not errors, errors
        return {"order":pair,"stale_shelf_count":b_count,"stored_replays":expected,"study_read_only":True}
    finally:
        ctx.close()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--baseline",type=Path,required=True)
    parser.add_argument("--candidate",type=Path,required=True)
    args=parser.parse_args()
    from playwright.sync_api import sync_playwright
    opts={"headless":True}
    if os.getenv("CHROMIUM"):
        opts["executable_path"]=os.environ["CHROMIUM"]
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(**opts)
        try:
            output={"chromium":browser.version}
            for label,root,fixed in (("baseline",args.baseline,False),("candidate",args.candidate,True)):
                with served(root) as url:
                    output[label]=[scenario(browser,url,pair,fixed) for pair in [(A,B),(B,A)]]
            print(json.dumps(output,ensure_ascii=False,indent=2))
        finally:
            browser.close()


if __name__=="__main__":
    main()
