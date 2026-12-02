"""Play all movements through the public UI and optionally refresh the screenshot set."""
import argparse
import os
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--screenshots", action="store_true")
args = parser.parse_args()
class QuietFiles(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietFiles, directory=ROOT)) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/index.html"
    executable = os.environ.get("CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome")
    browser = pw.chromium.launch(executable_path=executable, args=["--no-sandbox"])
    context = browser.new_context(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.add_init_script("""const orig = AudioContext.prototype.createOscillator;
    window.oscillatorCount=0; AudioContext.prototype.createOscillator=function(...args){
      window.oscillatorCount++; return orig.apply(this,args);
    };""")
    page.goto(url)
    page.get_by_role("heading", name="The first stroke").wait_for()
    page.locator("#library").click()
    assert page.locator(".movement:disabled").count() == 4
    page.keyboard.press("Escape")
    page.locator("#guide").click()
    assert page.locator("dialog").is_visible()
    page.keyboard.press("Escape")
    assert page.locator("#guide").evaluate("(e) => document.activeElement === e")
    def setting(label, option):
        page.get_by_role("group", name=label, exact=True).get_by_role("button", name=option, exact=True).click()
    def steps(n):
        for _ in range(n):
            page.locator("#step").click()
    def completed():
        assert page.locator("#verdict.success").is_visible(), page.locator("#verdict").inner_text()
    def screenshot(name):
        if args.screenshots:
            page.screenshot(path=ROOT / "evidence" / name, full_page=True, animations="disabled")
    def beat():
        return page.locator("#counter").inner_text()
    steps(12)
    assert "too early" in page.locator("#verdict").inner_text()
    page.locator("#locate").click()
    assert "02 / 12" in beat() and page.locator("#signal-wheel").get_attribute("aria-pressed")=="true"
    assert "2 cumulative inputs" in page.locator("#signal-detail").inner_text()
    page.locator("#inspection summary").click()
    setting("Wheel ratio", "÷ 4")
    steps(8)
    screenshot("desktop.png")
    before = beat()
    page.reload()
    assert beat() == before
    assert page.get_by_role("button", name="÷ 4").get_attribute("aria-pressed") == "true"
    # Saved replay remains the failed ÷2 take across a later edit. Exiting restores the new setup.
    page.locator("#replay").click()
    page.locator("#run").click()
    assert page.get_by_role("button", name="÷ 2").get_attribute("aria-pressed") == "true"
    page.locator("#rewind").click()
    assert beat() == before
    assert page.get_by_role("button", name="÷ 4").get_attribute("aria-pressed") == "true"
    steps(4)
    completed()
    page.locator("#next").click()
    setting("Pawl phase", "+3")
    steps(12)
    completed()
    assert "★☆☆" in page.locator("#verdict").inner_text()
    setting("Pawl phase", "+1")
    page.locator("#run").click()
    page.locator("#verdict.success").wait_for(timeout=9000)
    assert "★★★" in page.locator("#verdict").inner_text()
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth === window.innerWidth")
    page.wait_for_function("""document.getElementById("cell-beat-12").getBoundingClientRect().right <=
      document.querySelector(".trace-scroll").getBoundingClientRect().right + 1""")
    screenshot("phone.png")
    page.set_viewport_size({"width":1280,"height":900})
    page.locator("#next").click()
    setting("Wheel ratio", "÷ 4")
    page.locator("#tab1").click()
    setting("Wheel ratio", "÷ 3")
    steps(12)
    completed()
    page.locator("#next").click()
    steps(16)
    page.locator("#locate").click()
    assert "02 / 16" in beat()
    assert page.locator("#signal-drive").get_attribute("aria-pressed")=="true"
    assert page.locator("#inspect-voice").input_value()=="1"
    page.locator("#compare").click()
    comp=page.locator("#route-comparison").inner_text().lower()
    assert "2 total inputs · bell struck" in comp and "1 total input · wheel counting" in comp
    screenshot("signal-path.png")
    setting("Silver source", "Brass output")
    steps(4)
    assert "no pulse" in page.locator("#signal-drive").inner_text().lower()
    page.locator("#upstream").click()
    assert page.locator("#inspect-voice").input_value()=="0"
    assert page.locator("#signal-pawl").get_attribute("aria-pressed")=="true"
    assert "blocked the release" in page.locator("#signal-detail").inner_text()
    page.locator("#inspection summary").click()
    page.locator("#tab1").click()
    steps(12)
    completed()
    screenshot("cascade.png")
    page.locator("#next").click()
    setting("Wheel ratio","÷ 3")
    setting("Pawl phase","+1")
    page.locator("#tab1").click()
    setting("Silver source","Brass output")
    setting("Pawl phase","+2")
    steps(24)
    completed()
    assert page.locator("#next").evaluate("e => e === document.activeElement")
    page.locator("#next").press("Enter")
    page.keyboard.press("Escape")
    assert page.locator("#next").evaluate("e => e === document.activeElement")
    page.locator("#sound").click()
    page.locator("#cell-beat-9").click()
    assert page.evaluate("window.oscillatorCount")==4  # two bells, two partials each
    page.locator("#cell-beat-10").click()
    assert page.evaluate("window.oscillatorCount")==4  # silence
    page.locator("#sound").click()
    page.locator("#cell-beat-9").click()
    assert page.evaluate("window.oscillatorCount")==4  # muted
    assert "09 / 24" in beat() and "Silver: bell struck" in page.locator("#readout").inner_text()
    page.locator("#replay").click()
    page.locator("#verdict.success").wait_for(timeout=10000)
    assert "Recorded performance" in page.locator("#verdict").inner_text()
    page.locator("#run").click()
    assert "09 / 24" in beat()
    page.reload()
    assert "5 of 5" in page.locator("#progress").inner_text().lower()
    page.locator("#library").click()
    assert page.locator(".movement:disabled").count()==0
    assert page.locator(".movement em").all_text_contents()==["★★★"] * 5
    page.keyboard.press("Escape")
    page.locator("#sound").click()
    assert page.locator("#sound").get_attribute("aria-pressed") == "true"
    page.reload()
    assert page.locator("#sound").get_attribute("aria-pressed") == "true"
    page.evaluate("localStorage.setItem('escapement-room:v1', JSON.stringify({best:[0,3,3,3,3]}))")
    page.reload()
    assert "0 of 5" in page.locator("#progress").inner_text().lower()
    page.locator("#library").click()
    assert page.locator(".movement:disabled").count()==4
    page.keyboard.press("Escape")
    page.evaluate("localStorage.setItem('escapement-room:v1', '{invalid')")
    page.reload()
    assert page.locator("h1").inner_text()=="The first stroke"
    assert not errors, errors
    context.close()
    # Denied storage must still allow a full local play session.
    protected=browser.new_context(viewport={"width":320,"height":600})
    protected.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw Error('blocked')}})")
    small=protected.new_page()
    small.goto(url)
    small.locator("#step").click()
    assert "01 / 12" in small.locator("#counter").inner_text()
    assert "session only" in small.locator("#saved").inner_text().lower()
    assert small.evaluate("document.documentElement.scrollWidth === window.innerWidth")
    protected.close()
    browser.close()
    print("Chromium: all five chapters, deadlines, pause, scrub, replay isolation, unlocks, saved settings, sound toggle, keyboard, storage denial, 320/390 px layouts passed.")
