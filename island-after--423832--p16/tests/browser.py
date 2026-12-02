"""Exercise the shipped UI in Chromium and capture the live desktop and touch layouts."""
from contextlib import contextmanager
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
import json
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence"

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

@contextmanager
def site():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=ROOT))
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/"
    finally:
        server.shutdown()
        server.server_close()

def main():
    with site() as url, sync_playwright() as pw, TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
        page = browser.new_page(viewport={"width":1280,"height":900}, accept_downloads=True)
        problems=[]
        page.on("pageerror", lambda exc:problems.append(str(exc)))
        page.goto(url)
        page.locator(".legal").first.wait_for()
        page.screenshot(path=OUT/"desktop.png",full_page=True)
        page.click("#new")
        page.select_option("#mode","duet")
        page.click("#start")
        page.focus("#cell-15")
        page.keyboard.press("ArrowRight")
        page.keyboard.press("Enter")
        assert page.inner_text("#turnheading")=="Seal a square"
        page.screenshot(path=OUT/"seal.png",full_page=True)
        page.reload()
        page.wait_for_selector("#cell-15.legal")
        assert page.inner_text("#turnheading")=="Seal a square"
        page.click("#cell-15")
        assert page.inner_text("#turnheading")=="Tide to move"
        page.click("#prev")
        assert page.inner_text("#turnheading")=="Review position"
        page.reload()
        page.wait_for_selector("#live:not([disabled])")
        page.click("#live")
        page.click("#filemenu")
        with page.expect_download() as dl:page.click("#export")
        copy=Path(tmp)/"game.json"
        dl.value.save_as(copy)
        assert json.loads(copy.read_text())["moves"]==[{"to":16,"seal":15}]
        page.set_input_files("#importfile",{"name":"invalid.json","mimeType":"application/json","buffer":b"{}"})
        page.wait_for_selector("#fileerror:not(:empty)")
        page.set_input_files("#importfile",copy)
        page.wait_for_selector("dialog",state="hidden")
        page.click("#new")
        page.select_option("#pickchart","hinge")
        page.click("#start")
        page.click("#hint")
        assert "E4" in page.inner_text("#studyinfo")
        page.click("#overlay")
        page.click("#cell-31")
        assert page.locator("#cell-31").get_attribute("aria-label")=="D5, Coral beacon"
        assert "Shared" in page.locator("#cell-19").get_attribute("aria-label") or "Coral only" in page.locator("#cell-19").get_attribute("aria-label")
        assert page.locator("#counts span").all_text_contents()==["Coral only 1","Tide only 0","Shared 5"]
        page.click("#cancel")
        page.click("#overlay")
        page.click("#cell-25")
        page.click("#cell-24")
        page.wait_for_function("document.querySelector('#replaylabel').textContent === '2 / 2'")
        page.click("#overlay")
        assert page.locator(".tile.tint-coral").count()+page.locator(".tile.tint-tide").count()>0
        page.screenshot(path=OUT/"endgame.png",full_page=True)
        page.click("#filemenu")
        page.set_input_files("#importfile",ROOT/"examples"/"hinge-finish.json")
        page.wait_for_selector("#debrief:not([hidden])")
        assert page.inner_text("#turnheading")=="Coral wins"
        page.screenshot(path=OUT/"debrief.png",full_page=True)
        page.locator("#recap button").last.click()
        page.click("#tablebtn")
        assert "1 winning turn among 13" in page.inner_text("#tableintro")
        assert "Coral wins in 3 turns" in page.inner_text("#forecast")
        page.select_option("#candidate",index=1)
        assert "Tide wins" in page.inner_text("#forecast")
        while page.locator("#linenext").is_enabled():
            page.click("#linenext")
        assert "has no slide" in page.inner_text("#linecaption")
        page.screenshot(path=OUT/"variation.png")
        page.click("#close")
        page.click("#live")
        assert page.inner_text("#replaylabel")=="3 / 3"
        page.click("#filemenu")
        page.set_input_files("#importfile",ROOT/"examples"/"narrows-crossing.json")
        page.wait_for_function("document.querySelector('#chartname').textContent==='The Narrows'")
        page.wait_for_selector("#debrief:not([hidden])")
        captions=page.locator("#recap button").all_text_contents()
        assert captions[0].startswith("Turn 15") and captions[1].startswith("Before turn 21"),captions
        page.screenshot(path=OUT/"crossing.png",full_page=True)
        page.locator("#recap button").last.click()
        assert page.inner_text("#replaylabel")=="20 / 22"
        page.click("#tablebtn")
        assert "played" in page.locator("#candidate").inner_text()
        page.click("#close")
        mobile=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion="reduce")
        mobile.goto(url)
        mobile.locator(".legal").first.wait_for()
        mobile.screenshot(path=OUT/"mobile.png",full_page=True)
        mobile.locator(".legal").first.tap()
        assert mobile.inner_text("#turnheading")=="Seal a square"
        assert mobile.evaluate("document.body.scrollWidth<=window.innerWidth")
        standalone=browser.new_page()
        path=url+"offline.html"
        requests=[]
        def isolated(route):
            if route.request.url==path:
                route.continue_()
            else:
                requests.append(route.request.url)
                route.abort()
        standalone.route("http**/*", isolated)
        standalone.goto(path)
        standalone.locator(".legal").first.click(timeout=5000)
        standalone.locator(".legal").first.click()
        standalone.wait_for_function("document.querySelector('#replaylabel').textContent==='2 / 2'")
        assert not requests,requests
        print("Standalone HTML played human and navigator turns with all other HTTP requests denied.")
        assert not problems,problems
        print("Desktop 1280×900; touch 390×844; keyboard slide; source seal; pending and replay reload; file export, rejection, import; study hint, AI reply, territory overlay; no page errors.")
        browser.close()

if __name__=="__main__":
    main()
