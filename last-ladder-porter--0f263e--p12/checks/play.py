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


def settle(page):
    # Wait until this document's normal change handler releases its per-service lock.
    page.evaluate('''() => navigator.locks.request('last-ladder-porter.2.' + document.getElementById('boardSelect').value + '.writer', () => {})''')


def operate(control,touch=False):
    control.tap() if touch else control.click()
    settle(control.page)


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
        operate(s("rules")); assert s("help").is_visible()
        p.keyboard.press("Escape"); assert not s("help").is_visible()
        operate(s("hint")); assert "rung 1" in s("notice").inner_text()
        operate(s("step")); assert "passed its head" in s("readout").inner_text()
        operate(s("step")); assert "Missed connection" in s("result").inner_text()
        operate(s("back")); assert "1 / 2" in s("total").inner_text()
        operate(s("edit"))
        rung = p.locator("[data-r='0']")
        rung.focus(); p.keyboard.press("Space"); settle(p)
        assert s("cost").inner_text()=="1"
        operate(s("undo")); assert s("cost").inner_text()=="0"
        rung.focus(); p.keyboard.press("Enter"); settle(p); operate(s("step"))
        assert "Ada" in s("readout").inner_text() and "crossed" in s("readout").inner_text()
        state = s("readout").inner_text()
        p.reload(); assert s("readout").inner_text()==state
        operate(s("run")); assert "Service complete" in s("result").inner_text()
        with p.expect_download() as capture: operate(s("export"))
        capture.value.save_as(out/"first-service.json")
        artifact=json.loads((out/"first-service.json").read_text())
        assert artifact["result"]=="matched" and [(e["from"],e["to"],e["before"],e["after"]) for e in artifact["events"]]==[("A","B","→","←"),("B","A","←","→")]
        operate(s("edit")); operate(s("run"))
        p.wait_for_function("document.getElementById('result').innerText.includes('Service complete')")
        operate(s("next")); assert s("boardTitle").inner_text()==boards[1]["name"]
        report.append("Keyboard flip, undo, head pass, failure, rewind, refresh, successful inherited crossing, real download, directory advance.")
        for i in range(1,len(boards)):
            s("boardSelect").select_option(str(i))
            board=boards[i]; proof=solved[i]
            p.locator("[data-r='0']").focus(); p.keyboard.press("ArrowDown")
            assert p.evaluate("document.activeElement.dataset.r")=="1"
            for r,(a,b) in enumerate(zip(board["default"],proof["solution"])):
                if a!=b: operate(p.locator(f"[data-r='{r}']"))
            operate(s("run"))
            if len(board["rungs"])>1:
                operate(s("run"))
                assert "Continue" in s("run").inner_text()
            if i==4:
                for _ in range(4): operate(s("step"))
                p.screenshot(path=out/"desktop.png",full_page=True)
            while not s("step").is_disabled(): operate(s("step"))
            assert "assigned exits" in s("result").inner_text()
            assert "missed" not in s("passengers").inner_text()
        assert "All eight services complete" in s("result").inner_text()
        p.reload(); assert "All eight" in s("result").inner_text()
        p.screenshot(path=out/"all-eight.png",full_page=True)
        operate(s("reset")); assert s("cost").inner_text()=="0" and "0 / " in s("total").inner_text()
        report.append("All eight unique solutions dispatched via the normal controls. Terminal completion, reload, restart and persisted completion checked.")
        mobile=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,has_touch=True,is_mobile=True,reduced_motion="reduce")
        m=mobile.new_page(); m.on("pageerror", lambda exc: problems.append(str(exc)))
        m.goto(url)
        m.locator("#boardSelect").select_option("2")
        operate(m.locator("[data-r='0']"), touch=True); operate(m.locator("#step"), touch=True)
        assert "1 /" in m.locator("#total").inner_text()
        operate(m.locator("#log summary"), touch=True); assert m.locator("#events li").count()==1
        m.evaluate("scrollTo(0,0)"); m.screenshot(path=out/"mobile.png",full_page=True)
        assert m.evaluate("document.documentElement.scrollWidth<=innerWidth")
        operate(m.locator("#back"), touch=True); assert m.locator("[data-r='0']").is_enabled()
        box=m.locator("[data-r='1']").bounding_box(); assert min(box["height"],box["width"])>=44
        m.set_viewport_size({"width":320,"height":650}); m.locator("#boardSelect").select_option("7")
        assert m.evaluate("document.documentElement.scrollWidth<=innerWidth")
        operate(m.locator("[data-r='7']"), touch=True); assert m.locator("#cost").inner_text()=="1"
        report.append("390×844 touch flip, step, journey log, backward step and 44px target. 320px narrow layout and eighth rung operated. Reduced-motion context.")
        p.evaluate("localStorage.clear();sessionStorage.clear();localStorage.setItem('last-ladder-porter.1','{bad')"); p.reload()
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
