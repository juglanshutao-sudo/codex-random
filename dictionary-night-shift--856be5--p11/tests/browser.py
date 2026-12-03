"""Exercise and photograph the offline reader using only its local HTTP origin."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os
import re
import shutil
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "evidence"
OUTPUT.mkdir(exist_ok=True)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def capture(page, filename):
    page.screenshot(path=str(OUTPUT / filename), full_page=True, animations="disabled")


def operate(page):
    page.locator("#back").focus()
    page.keyboard.press("Enter")
    assert page.locator("#shift").inner_text() == "-1"
    page.locator(".word").nth(2).focus()
    page.keyboard.press("Space")
    assert page.locator(".word").nth(2).get_attribute("aria-pressed") == "true"
    assert page.locator(".word").nth(2).evaluate("e=>e===document.activeElement")
    page.get_by_role("button", name="身体内侧").click()
    page.locator("#compare").click()
    assert page.locator(".original").count() == 5
    assert page.locator(".word").all_text_contents() == ["肩窝", "掌纹", "路牌"]
    page.locator("#detail summary").click()
    page.get_by_role("button", name="第2行加一格").click()
    assert page.locator(".word").first.inner_text() == "指节"
    assert "已钉住" in page.locator("#inspector").inner_text()
    capture(page, "desktop-annotated.png")
    page.get_by_role("button", name="23:49，长江 · 桥中").click()
    page.locator("#next").click()
    page.get_by_role("button", name="23:41，武昌 · 桥头").click()
    return page.locator(".word").all_text_contents()


def main():
    handler = partial(QuietHandler, directory=str(ROOT))
    errors, remote = [], []
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:" + str(server.server_port)
        exe = os.getenv("CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome")
        browser = pw.chromium.launch(executable_path=exe, args=["--no-sandbox"])
        print("Chromium", browser.version)
        desk = browser.new_context(viewport={"width":1280,"height":900}, locale="zh-CN")
        page = desk.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda req: remote.append(req.url) if not req.url.startswith(url + "/") else None)
        page.goto(url)
        page.evaluate("document.fonts.ready")
        assert page.locator("#title").inner_text() == "把雨带上桥"
        assert page.locator("#undo").is_disabled()
        capture(page, "desktop.png")
        expected = operate(page)
        route = [["whole",-1],["pin",3,1],["book",1],["line",1,1],["station",1],["whole",1],["station",0]]
        with tempfile.TemporaryDirectory() as tmp, page.expect_download() as save:
            page.locator("#save").click()
            download = save.value
            file = Path(tmp) / "roundtrip.json"
            download.save_as(str(file))
            assert json.loads(file.read_text())["events"] == route
            page.reload()
            assert page.locator(".word").all_text_contents() == expected
            page.get_by_role("button", name="载入作者谱「捎给旧地址」").click()
            page.locator("#open").click()
            page.locator("#file").set_input_files(str(ROOT / "samples/invalid-pin.json"))
            page.wait_for_selector("#loaderror:not(:empty)")
            assert page.locator("#title").inner_text() == "末站没有雨"
            page.locator("#code").fill("NS2.W9")
            page.locator("#restore").click()
            assert "版本" in page.locator("#loaderror").inner_text()
            page.locator("#file").set_input_files(str(file))
            page.wait_for_selector("#loader", state="hidden")
            assert page.locator(".word").all_text_contents() == expected
        page.get_by_role("button", name="载入作者谱「捎给旧地址」").click()
        page.get_by_role("button", name="载入作者谱「江声倒着走」").click()
        page.reload()
        page.locator("#returnscore").click()
        assert page.locator("#title").inner_text() == "末站没有雨"
        page.reload()
        page.locator("#returnscore").click()
        assert page.locator(".word").all_text_contents() == expected
        assert page.locator("#paper code").inner_text() == "NS1.W-1.P4,2.B2.L2,1.S2.W1.S1"
        print("Saved reader score → two author scores → reload → return twice across reloads; full history restored")
        print("Desktop 1280×900 keyboard, focus, per-line change, pin, comparison, station navigation, JSON download/reopen and bad input retention passed")
        paper_code = page.locator("#paper code").text_content()
        assert paper_code == "NS1.W-1.P4,2.B2.L2,1.S2.W1.S1"
        page.evaluate("window.print=()=>{window.__printInvoked=true}")
        page.locator("#print").click()
        assert page.evaluate("window.__printInvoked")
        pdf = OUTPUT / "reader-ticket.pdf"
        page.pdf(path=str(pdf), prefer_css_page_size=True, print_background=True, display_header_footer=False)
        contents = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"], text=True)
        assert "把雨带上桥" in contents and "指节" in contents and paper_code in contents
        assert contents.count("\f") == 1
        printed_code = re.search(r"NS1[.A-Z0-9,-]*", contents).group()
        subprocess.run(["pdftoppm", "-f", "1", "-l", "1", "-r", "110", "-png", "-singlefile", str(pdf), str(OUTPUT / "print")], check=True)
        page.get_by_role("button", name="载入作者谱「捎给旧地址」").click()
        page.locator("#open").click()
        page.locator("#code").fill(printed_code)
        page.locator("#restore").click()
        assert page.locator(".word").all_text_contents() == expected
        page.locator("#undo").click()
        assert page.locator("#title").inner_text() == "江心换座"
        page.locator("#undo").click()
        assert page.locator("#shift").inner_text() == "0"
        print("A5 single page: DOM→PDF→extracted paper score→reader; all 7 events retained, final station and last shift individually reversible")
        page.get_by_role("button", name="逐步展读《江声倒着走》").click()
        assert page.locator("#walkCount").inner_text() == "0 / 4 步"
        assert page.locator("#stepText p").first.inner_text() == "雨跟着最后一个人上车。"
        for _ in range(4): page.locator("#stepNext").click()
        assert "邮戳" in page.locator("#stepText").inner_text() and page.locator("#stepNext").is_disabled()
        assert page.locator("#title").inner_text() == "江心换座"
        page.locator("#clip").click()
        frozen = page.locator("#pairCodes code").first.text_content()
        page.locator("#pairChoice").select_option("author-1")
        page.get_by_role("button", name="取第2行的「口信」入本稿").click()
        assert page.locator(".word").first.inner_text() == "口信" and page.locator(".word").first.get_attribute("aria-pressed")=="true"
        assert "NS2." in page.locator("#paper code").text_content()
        assert page.locator("#pairLines").locator("p").count()==10
        page.locator("#steps summary").click()
        page.screenshot(path=str(OUTPUT/"pair-desktop.png"), full_page=True, animations="disabled")
        page.locator("#printPair").click()
        double_pdf = OUTPUT / "parallel-poem.pdf"
        page.pdf(path=str(double_pdf), prefer_css_page_size=True, print_background=True, display_header_footer=False)
        parallel = subprocess.check_output(["pdftotext","-layout",str(double_pdf),"-"], text=True)
        assert parallel.count("\f")==1 and parallel.count("江走它的，车走它的。")==2, parallel
        for word in ["口信","邮戳","旧址","桥墩","栏杆"]: assert word in parallel, parallel
        printed = re.findall(r"NS[12][.A-Z0-9,-]*", parallel)
        assert printed == page.locator("#pairCodes code").all_text_contents(), (printed,parallel)
        subprocess.run(["pdftoppm","-f","1","-l","1","-r","110","-png","-singlefile",str(double_pdf),str(OUTPUT/"parallel-print")],check=True)
        with page.expect_download() as saved_pair:
            page.locator("#save").click()
        saved_pair.value.save_as(str(OUTPUT/"adopted-reading.json"))
        page.reload(); page.locator("#spreadToggle").click()
        assert page.locator("#pairChoice").input_value()=="author-1"
        page.locator("#pairChoice").select_option("clip")
        assert page.locator("#pairCodes code").first.text_content()==frozen
        page.locator("#undo").click()
        assert page.locator(".word").first.inner_text()=="铆钉"
        for code, first in zip(printed, ["口信", "口信"]):
            page.locator("#open").click(); page.locator("#code").fill(code); page.locator("#restore").click()
            assert page.locator(".word").first.inner_text()==first
        print("Read-only four-step author replay; occurrence-level adoption, independent return codes, frozen draft after reload, undo and A5 landscape parallel PDF roundtrip passed.")
        touch = browser.new_context(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True, device_scale_factor=1, reduced_motion="reduce")
        mobile = touch.new_page()
        mobile.on("pageerror", lambda e: errors.append(str(e)))
        mobile.goto(url)
        mobile.get_by_role("button", name="载入作者谱「江声倒着走」").tap()
        mobile.locator(".word").first.tap()
        assert mobile.locator(".word").first.get_attribute("aria-pressed") == "true"
        mobile.get_by_role("button", name="身体内侧").tap()
        assert mobile.locator(".word").first.inner_text() == "口信"
        mobile.evaluate("window.scrollTo(0,0)")
        assert mobile.evaluate("document.documentElement.scrollWidth===innerWidth")
        capture(mobile, "mobile.png")
        mobile.set_viewport_size({"width":320,"height":700})
        assert mobile.evaluate("document.documentElement.scrollWidth===innerWidth")
        mobile.locator("#detail summary").tap()
        mobile.get_by_role("button", name="第3行减一格").tap()
        assert "行距 0" in mobile.locator(".insrow").nth(1).inner_text()
        mobile.get_by_role("button",name="逐步展读《江声倒着走》").tap()
        mobile.locator("#stepNext").tap()
        mobile.locator("#pairChoice").select_option("original")
        mobile.get_by_role("button",name="取第2行的「铆钉」入本稿").tap()
        assert mobile.locator(".word").first.inner_text()=="铆钉"
        mobile.locator("#steps summary").tap()
        assert mobile.evaluate("document.documentElement.scrollWidth===innerWidth")
        mobile.locator("#pair").screenshot(path=str(OUTPUT/"pair-mobile.png"))
        print("Touch 390×844 / 320×700 width, reduced motion, pinned cross-bank word and line step passed")
        assert not errors and not remote, (errors, remote)
        print("Page errors: 0; external requests: 0")
        browser.close()
        server.shutdown()


if __name__ == "__main__":
    main()
