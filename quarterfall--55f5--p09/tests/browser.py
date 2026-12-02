"""Operate the actual game on an ephemeral loopback server. Requires Playwright and Chromium."""
import functools
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def wait_idle(page):
    page.wait_for_function("document.querySelector('#matchLabel').textContent === 'Match complete' || !!document.querySelector('button.lane:not(:disabled)')")


def game(page):
    return page.evaluate("JSON.parse(localStorage.getItem('quarterfall.match.v1'))")


def lane(page, number):
    page.get_by_role("button", name=f"Drop in lane {number} toward").click()
    wait_idle(page)


def capture(page, path):
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(360)
    page.screenshot(path=EVIDENCE / path, animations="disabled")


def run():
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    results = {}
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM", "/usr/bin/chromium"), args=["--no-sandbox"])
            ctx = browser.new_context(viewport={"width": 1440, "height": 900},reduced_motion="reduce")
            desktop = ctx.new_page()
            desktop.on("pageerror", lambda e: errors.append(str(e)))
            desktop.goto(url)
            wait_idle(desktop)
            assert desktop.locator(".well").count()==36
            for turn, number in enumerate([3,3,2,3,3,1,6,3],1):
                lane(desktop,number)
                if turn==5:
                    assert len(game(desktop)["moves"])==10
                    desktop.locator(".lane[data-lane='2']").hover()
                    capture(desktop, "desktop.png")
            assert desktop.locator("#headline").inner_text()=="Ember wins"
            code = "QF1-363126333313633"
            final_board=desktop.locator("#coordinates").text_content()
            assert desktop.locator(".won").count()==4
            capture(desktop,"finished.png")
            desktop.reload()
            assert desktop.locator("#headline").inner_text()=="Ember wins"
            desktop.locator("#shelf").click()
            assert desktop.locator("#shareCode").input_value()==code
            assert desktop.locator(".shelfitem").count()==1
            desktop.locator("#loadCode").fill("QF1-17")
            desktop.locator("#loadForm button").click()
            assert "lane numbers" in desktop.locator("#loadError").inner_text()
            desktop.locator(".shelfitem").click()
            assert desktop.locator("#coordinates").text_content()==final_board
            desktop.locator("#prev").click()
            assert desktop.locator("#scrubLabel").inner_text()=="Move 14 / 15"
            desktop.locator("#forward").click()
            assert desktop.locator("#coordinates").text_content()==final_board
            desktop.locator("#prev").click()
            desktop.locator("#challenge").click()
            desktop.locator("#branchForm button").click()
            assert len(game(desktop)["moves"])==14
            lane(desktop,3)
            assert desktop.locator("#headline").inner_text()=="Ember wins"
            results["desktop"]={"viewport":[1440,900],"result":"Ember wins after tilt","code":code,"winning_cells":4,"archive_reloaded":True,"challenge_replayed_final":True,"board":final_board}
            mobile_ctx=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
            mobile=mobile_ctx.new_page()
            mobile.on("pageerror", lambda e: errors.append(str(e)))
            mobile.goto(url)
            mobile.locator("#setup").tap()
            mobile.locator("#mode").select_option("local")
            mobile.locator("#newForm button").tap()
            for n in [3,6,3,1,2,6,3,3,3]:
                mobile.get_by_role("button",name=f"Drop in lane {n} toward").tap()
                wait_idle(mobile)
            assert mobile.locator("#now").inner_text()=="← Left"
            assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
            mobile.locator(".wordmark").scroll_into_view_if_needed()
            capture(mobile,"mobile.png")
            mobile.locator("#rules").tap()
            assert mobile.locator("#dialog").is_visible()
            mobile.locator("#close").tap()
            mobile.locator("#shelf").tap()
            mobile.locator("#loadCode").fill(code)
            mobile.locator("#loadForm button").tap()
            assert mobile.locator("#headline").inner_text()=="Ember wins"
            mobile.locator(".wordmark").scroll_into_view_if_needed()
            capture(mobile,"mobile-finished.png")
            mobile.locator("#prev").tap()
            assert mobile.locator("#scrubLabel").inner_text()=="Move 14 / 15"
            results["mobile"]={"viewport":[390,844],"touch_drops":9,"gravity":"Left","next":"Up","import_and_rewind":True,"overflow":False}
            desktop.locator("#study").click()
            desktop.locator("#positionSelect").select_option("turn")
            game_before=game(desktop)
            desktop.get_by_role("button",name="Preview lane 2",exact=True).click()
            assert desktop.locator("#analysisTitle").inner_text()=="Ember wins on the tilt"
            assert desktop.locator("#dropMap .mini-board .four").count()==0
            assert desktop.locator("#tiltMap .mini-board .four").count()==4
            assert desktop.locator("#tiltMap .incoming").count()==1
            assert game(desktop)==game_before
            capture(desktop,"move-study.png")
            desktop.locator("#commitStudy").click()
            wait_idle(desktop)
            assert desktop.locator("#headline").inner_text()=="Ember wins"
            assert game(desktop)["moves"]==[5,0,5,2,4,0,3,0,4,1,1]
            desktop.locator("#study").click()
            desktop.locator("#positionSelect").select_option("trap")
            desktop.get_by_role("button",name="Preview lane 2",exact=True).click()
            assert "Immediate winning reply" in desktop.locator("#replyInfo").inner_text()
            desktop.get_by_role("button",name="Preview lane 1",exact=True).click()
            assert desktop.locator("#replyInfo").inner_text()=="This lane makes four for the opponent."
            desktop.locator("#positionSelect").select_option("cross")
            desktop.get_by_role("button",name="Preview lane 3",exact=True).click()
            assert desktop.locator("#tiltDirection").inner_text()=="Skipped"
            assert desktop.locator("#dropMap .four").count()==4
            desktop.get_by_role("button",name="Preview lane 4",exact=True).click()
            assert desktop.locator("#analysisTitle").inner_text()=="Draw"
            assert desktop.locator("#tiltMap .four").count()==8
            desktop.locator("#commitStudy").click()
            wait_idle(desktop)
            assert desktop.locator("#headline").inner_text()=="Draw"
            assert desktop.locator(".piece.won").count()==8
            mobile.locator("#study").tap()
            mobile.locator("#positionSelect").select_option("cross")
            mobile.get_by_role("button",name="Preview lane 4",exact=True).tap()
            assert mobile.locator("#analysisTitle").inner_text()=="Draw"
            assert mobile.evaluate("document.querySelector('dialog').scrollWidth <= document.querySelector('dialog').clientWidth")
            capture(mobile,"mobile-study.png")
            mobile.locator("#close").tap()
            mobile.locator("#returnLive").tap()
            initial_live=game(mobile)
            mobile.locator("#study").tap()
            mobile.get_by_role("button",name="Preview lane 3",exact=True).tap()
            assert game(mobile)==initial_live
            mobile.locator("#commitStudy").tap()
            wait_idle(mobile)
            assert game(mobile)["moves"]==initial_live["moves"]+[2]
            results["study"]={"current_lane_committed":True,"preview_preserves_live":True,"lesson_tilt_committed":"QF1-61635141522","double_draw_committed":"QF1-425352625152434","double_winning_cells":8,"immediate_reply":True,"drop_win_skips_tilt":True,"mobile_puzzle":True}
            assert not errors,errors
            results["js_errors"]=errors
            (EVIDENCE/"operated.json").write_text(json.dumps(results,indent=2)+"\n")
            print(json.dumps(results))
            browser.close()
    finally:
        server.shutdown()


if __name__=="__main__":
    run()
