"""Exercise the normal browser entry point on a loopback HTTP server."""
import functools
import http.server
import json
import pathlib
import shutil
import threading
import tempfile
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def exercise(base, chromium, screenshots):
    errors = []
    desktop = chromium.new_context(viewport={"width": 1280, "height": 820})
    page = desktop.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base)
    page.get_by_text("The North Gate", exact=True).wait_for()
    page.screenshot(path=screenshots / "desktop.png")
    assert page.locator(".players").bounding_box()["y"] + page.locator(".players").bounding_box()["height"] <= 820
    assert page.locator(".node").count() == 24
    page.locator('[data-point="0"]').focus()
    page.keyboard.press("ArrowRight")
    assert page.evaluate("document.activeElement.dataset.point") == "1"
    page.get_by_role("button", name="Middle", exact=True).focus()
    page.keyboard.press("Enter")
    page.get_by_role("button", name="Clockwise", exact=True).focus()
    page.keyboard.press("Space")
    assert page.locator("#toMove").text_content() == "Ivory to capture"
    page.screenshot(path=screenshots / "capture.png")
    page.locator(".allowed").first.focus()
    page.keyboard.press("Enter")
    assert page.locator("#toMove").text_content() == "Study solved"
    page.locator("#proofOpen").click()
    assert page.locator("#proofTable tbody tr").count() == 6
    assert page.locator("#proofTable .winning").inner_text().endswith("north spoke")
    page.screenshot(path=screenshots / "solution.png")
    page.get_by_role("button",name="Close solution").click()
    page.reload()
    page.get_by_text("Study solved", exact=True).wait_for()
    page.locator("#recordOpen").click()
    with page.expect_download() as result:
        page.locator("#export").click()
    exported = json.loads(pathlib.Path(result.value.path()).read_text())
    assert len(exported["actions"]) == 2 and exported["start"] == "north"
    page.locator("#watch").click()
    assert "Step 0 / 2" == page.locator("#frame").text_content()
    page.locator("#next").click()
    assert page.locator("#toMove").text_content() == "Ivory to capture"
    page.locator("#back").click()
    page.locator("#exitReview").click()
    page.get_by_role("button", name="Study 2: Twin Spokes").click()
    page.locator("[data-ring='1']").click()
    page.locator("#right").click()
    page.locator(".allowed").first.click()
    assert page.locator("#toMove").text_content() == "Study solved"
    page.locator("#newOpen").click()
    page.locator("#seed").fill("1109")
    page.get_by_role("button", name="Start match").click()
    page.locator('[data-point="0"]').click()
    page.locator("#recordOpen").click()
    assert page.locator("#history li").count() == 1
    page.wait_for_timeout(700)
    with page.expect_download() as partial:
        page.locator("#export").click()
    saved_step = json.loads(pathlib.Path(partial.value.path()).read_text())
    assert len(saved_step["actions"]) == page.locator("#history li").count() == 1
    page.get_by_role("button",name="Close move record").click()
    page.wait_for_function("document.querySelectorAll('.node.cinder').length===1")
    page.get_by_text("Ivory to play", exact=True).wait_for()
    page.locator("#recordOpen").click()
    assert page.locator("#history li").count() == 2
    page.locator("#upload").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b"{}"})
    page.get_by_text("Could not open record.", exact=False).wait_for()
    assert page.locator("#history li").count() == 2
    page.locator("#upload").set_input_files({"name":"ok.json","mimeType":"application/json","buffer":json.dumps(exported).encode()})
    page.locator("#reviewBar").wait_for()
    page.locator("#exitReview").click()
    assert page.locator("#toMove").text_content() == "Study solved"
    mobile = chromium.new_context(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True, device_scale_factor=1, reduced_motion="reduce")
    m = mobile.new_page()
    m.on("pageerror", lambda error: errors.append(str(error)))
    m.goto(base)
    m.get_by_text("The North Gate",exact=True).wait_for()
    assert m.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert m.locator("#right").bounding_box()["y"] + m.locator("#right").bounding_box()["height"] <= 844
    assert m.locator("#goal").bounding_box()["y"] < m.locator("#plate").bounding_box()["y"]
    m.screenshot(path=screenshots / "mobile.png",full_page=True)
    m.get_by_role("button",name="Study 3: The Last Outsider").tap()
    m.locator("[data-ring='2']").tap()
    m.locator("#right").tap()
    assert m.locator(".allowed").count() == 1
    m.evaluate("scrollTo(0, 0)")
    m.wait_for_timeout(400)
    m.screenshot(path=screenshots / "mobile-capture.png")
    m.locator('[data-point="0"]').tap()
    assert m.locator("#toMove").text_content() == "Ivory to capture"
    m.locator(".allowed").tap()
    assert m.locator("#toMove").text_content() == "Study solved"
    m.locator("#proofOpen").tap()
    assert "Middle E" in m.locator("#proofTargets").inner_text()
    m.get_by_role("button",name="Close solution").tap()
    m.locator("#rulesOpen").tap()
    m.locator("#rules").wait_for()
    assert m.locator("#rules").evaluate("r=>r.getBoundingClientRect().right <= innerWidth")
    m.get_by_role("button",name="Close rulebook").tap()
    assert not errors, errors
    desktop.close()
    mobile.close()

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--screenshots",type=pathlib.Path)
    opts=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp, http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(QuietHandler,directory=ROOT)) as server:
        folder=opts.screenshots or pathlib.Path(tmp)
        folder.mkdir(parents=True, exist_ok=True)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox","--disable-background-networking"])
            exercise("http://127.0.0.1:"+str(server.server_port),browser,folder)
            browser.close()
        server.shutdown()
    print("PASS desktop keyboard, 3 tactical studies, touch, capture protection, seed 1109 bot reply, save/reload, export/import, illegal replay rejection, board review, rulebook and no page errors")
