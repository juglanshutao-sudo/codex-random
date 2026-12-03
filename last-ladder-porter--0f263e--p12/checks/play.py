"""Drive the delivered offline HTML in real Chromium. Output directory is selectable."""
import argparse
import json
import shutil
from threading import Thread
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from prove import ROOT, boards, enumerate_boards


class QuietHTTP(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(out):
    out.mkdir(exist_ok=True, parents=True)
    solved = enumerate_boards()
    report = []
    problems = []
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHTTP,directory=str(ROOT))) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        url=f"http://127.0.0.1:{server.server_port}/"
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox","--disable-dev-shm-usage"])
        ctx = browser.new_context(viewport={"width":1360,"height":900}, accept_downloads=True)
        p = ctx.new_page()
        p.on("pageerror", lambda exc: problems.append(str(exc)))
        p.goto(url)
        s = lambda id: p.locator("#"+id)
        assert s("undo").is_disabled() and s("back").is_disabled()
        s("rules").click(); assert s("help").is_visible()
        p.keyboard.press("Escape"); assert not s("help").is_visible()
        s("hint").click(); assert "rung 1" in s("notice").inner_text()
        s("step").click(); assert "passed its head" in s("readout").inner_text()
        s("step").click(); assert "Missed connection" in s("result").inner_text()
        s("back").click(); assert "1 / 2" in s("total").inner_text()
        s("edit").click()
        rung = p.locator("[data-r='0']")
        rung.focus(); p.keyboard.press("Space")
        assert s("cost").inner_text()=="1"
        s("undo").click(); assert s("cost").inner_text()=="0"
        rung.focus(); p.keyboard.press("Enter"); s("step").click()
        assert "Ada" in s("readout").inner_text() and "crossed" in s("readout").inner_text()
        state = s("readout").inner_text()
        p.reload(); assert s("readout").inner_text()==state
        s("run").click(); assert "Service complete" in s("result").inner_text()
        with p.expect_download() as capture: s("export").click()
        capture.value.save_as(out/"first-service.json")
        artifact=json.loads((out/"first-service.json").read_text())
        assert artifact["result"]=="matched" and [(e["from"],e["to"],e["before"],e["after"]) for e in artifact["events"]]==[("A","B","→","←"),("B","A","←","→")]
        s("edit").click(); s("run").click()
        p.wait_for_function("document.getElementById('result').innerText.includes('Service complete')")
        s("next").click(); assert s("boardTitle").inner_text()==boards[1]["name"]
        report.append("Keyboard flip, undo, head pass, failure, rewind, refresh, successful inherited crossing, real download, directory advance.")
        for i in range(1,len(boards)):
            s("boardSelect").select_option(str(i))
            board=boards[i]; proof=solved[i]
            p.locator("[data-r='0']").focus(); p.keyboard.press("ArrowDown")
            assert p.evaluate("document.activeElement.dataset.r")=="1"
            for r,(a,b) in enumerate(zip(board["default"],proof["solution"])):
                if a!=b: p.locator(f"[data-r='{r}']").click()
            s("run").click()
            if len(board["rungs"])>1:
                s("run").click()
                assert "Continue" in s("run").inner_text()
            if i==4:
                for _ in range(4): s("step").click()
                p.screenshot(path=out/"desktop.png",full_page=True)
            while not s("step").is_disabled(): s("step").click()
            assert "assigned exits" in s("result").inner_text()
            assert "missed" not in s("passengers").inner_text()
        assert "All eight services complete" in s("result").inner_text()
        p.reload(); assert "All eight" in s("result").inner_text()
        p.screenshot(path=out/"all-eight.png",full_page=True)
        s("reset").click(); assert s("cost").inner_text()=="0" and "0 / " in s("total").inner_text()
        report.append("All eight unique solutions dispatched via the normal controls. Terminal completion, reload, restart and persisted completion checked.")
        mobile=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,has_touch=True,is_mobile=True,reduced_motion="reduce")
        m=mobile.new_page(); m.on("pageerror", lambda exc: problems.append(str(exc)))
        m.goto(url)
        m.locator("#boardSelect").select_option("2")
        m.locator("[data-r='0']").tap(); m.locator("#step").tap()
        assert "1 /" in m.locator("#total").inner_text()
        m.locator("#log summary").tap(); assert m.locator("#events li").count()==1
        m.evaluate("scrollTo(0,0)"); m.screenshot(path=out/"mobile.png",full_page=True)
        assert m.evaluate("document.documentElement.scrollWidth<=innerWidth")
        m.locator("#back").tap(); assert m.locator("[data-r='0']").is_enabled()
        box=m.locator("[data-r='1']").bounding_box(); assert min(box["height"],box["width"])>=44
        m.set_viewport_size({"width":320,"height":650}); m.locator("#boardSelect").select_option("7")
        assert m.evaluate("document.documentElement.scrollWidth<=innerWidth")
        m.locator("[data-r='7']").tap(); assert m.locator("#cost").inner_text()=="1"
        report.append("390×844 touch flip, step, journey log, backward step and 44px target. 320px narrow layout and eighth rung operated. Reduced-motion context.")
        p.evaluate("localStorage.setItem('last-ladder-porter.1','{bad')"); p.reload()
        assert s("boardTitle").inner_text()==boards[0]["name"] and s("step").is_enabled()
        assert not problems, problems
        report.append("Malformed storage recovery. No uncaught browser errors. Chromium "+browser.version)
        browser.close()
        server.shutdown()
    print("\n".join(report))


if __name__ == "__main__":
    arg=argparse.ArgumentParser()
    arg.add_argument("out",type=Path)
    check(arg.parse_args().out)
