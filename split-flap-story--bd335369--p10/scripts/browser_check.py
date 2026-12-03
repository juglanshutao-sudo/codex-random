"""Open the local pages in Chromium, exercise the controls, export and inspect PDF."""
import json
import math
import os
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import pymupdf

base = Path(__file__).resolve().parents[1]
out = base / "evidence" / "v3"
out.mkdir(parents=True, exist_ok=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(base)))
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/index.html"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_BIN", "/usr/bin/chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1320, "height": 900}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(url)
    page.evaluate("document.fonts.ready")
    score = page.evaluate("score")
    total = len(score["frames"])
    assert page.locator("#board").inner_text().replace("\n", "") == "BRIDGE"
    page.screenshot(path=out / "desktop-opening.png", full_page=False)
    def pose():
        return page.locator(".flap").all_text_contents()
    def go(n):
        page.locator("#scrub").fill(str(n))
    expected = [f["word"] for f in score["frames"]]
    seen = []
    for n in range(total):
        seen.append("".join(pose()))
        page.locator("#next").click()
    assert seen == expected and "".join(pose()) == expected[0]
    for k in range(6):
        page.locator("#wheel").select_option(str(k))
        ring = page.evaluate("j => story.rings[j]", k)
        initial = page.locator(".active").inner_text()
        start = ring.index(initial if initial != "␣" else " ")
        for t in range(1, len(ring)+1):
            page.locator("#jog").click()
            assert page.locator(".active").inner_text() == (ring[(start+t)%len(ring)].strip() or "␣")
    page.locator("#wheel").select_option("0")
    page.clock.install()
    page.locator("#play").click()
    page.clock.run_for(320*4)
    assert "".join(pose()) == "I KEPT"
    page.locator("#play").click()
    n = page.locator("#num").inner_text()
    page.clock.run_for(1000)
    assert page.locator("#num").inner_text() == n
    go(13)
    assert page.locator(".flap.change").count() == 0
    page.screenshot(path=out / "desktop-cue.png", full_page=False)
    page.locator("#play").click()
    page.clock.run_for(320*50)
    assert "".join(pose()) == "UPLAND" and page.locator("#play").inner_text().endswith("播放复位")
    page.locator("#play").click()
    page.clock.run_for(320*total)
    assert "".join(pose()) == "BRIDGE" and page.locator("#play").inner_text().endswith("播放改站")
    mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, reduced_motion="reduce")
    m = mobile.new_page()
    m.goto(url)
    m.evaluate("document.fonts.ready")
    for _ in range(4): m.locator("#next").tap()
    assert "".join(m.locator(".flap").all_text_contents()) == "I KEPT"
    assert m.evaluate("document.documentElement.scrollWidth === innerWidth")
    assert m.locator(".flap").first.evaluate("x => getComputedStyle(x).animationName") == "none"
    m.wait_for_timeout(350)
    m.screenshot(path=out / "mobile-cue.png", full_page=False)
    m.locator("#trialwheel").select_option("1")
    m.locator("#delay").fill("4")
    assert m.locator("#trialcount").inner_text() == "3 拍 / 0.96 秒"
    for _ in range(6): m.locator("#forwardbeat").tap()
    assert m.locator("#forwardbeat").is_disabled() and m.locator("#trialword").inner_text() == "I KEPT"
    m.locator(".timing").screenshot(path=out / "mobile-timing.png")
    assert m.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.locator("#trialwheel").select_option("1")
    page.locator("#delay").fill("4")
    for _ in range(4): page.locator("#forwardbeat").click()
    assert page.locator("#trialword").inner_text() == "I KEPT" and "第 7 至 9 拍" in page.locator("#trialnote").inner_text()
    page.locator(".timing").screenshot(path=out / "desktop-timing.png")
    page.locator("#delay").fill("7")
    assert "0 拍" in page.locator("#trialcount").inner_text()
    page.locator("#trialphrase").select_option("2")
    page.locator("#delay").fill("9")
    assert "无需启动" in page.locator("#trialnote").inner_text() and "7 拍" in page.locator("#trialcount").inner_text()
    for _ in range(3): page.locator("#backbeat").click()
    assert page.locator("#backbeat").is_disabled()
    assert "".join(pose()) == "BRIDGE"
    page.locator("#scrub").focus()
    page.keyboard.press("End")
    assert page.locator("#num").inner_text() == str(total)
    page.keyboard.press("Home")
    assert page.locator("#num").inner_text() == "01"
    page.locator(".printlink").click()
    assert page.url.endswith("/print.html") and page.locator(".card").count() == total
    page.evaluate("document.fonts.ready")
    assert ["".join(c.locator("span").all_text_contents()) for c in page.locator(".pboard").all()] == expected
    with page.expect_download() as d:
        page.get_by_role("link",name="下载 PDF").click()
    with pymupdf.open(d.value.path()) as old:
        saved_text = [p.get_text() for p in old]
    page.pdf(path=base / "flipbook.pdf", prefer_css_page_size=True, print_background=True)
    browser.close()
assert not errors, errors
with pymupdf.open(base / "flipbook.pdf") as doc:
    assert len(doc) == math.ceil(total/8)
    assert saved_text == [p.get_text() for p in doc]
    counts=[]
    for i,p in enumerate(doc):
        text=p.get_text()
        assert "A4" in text and "320 ms" in text
        assert abs(p.rect.width/72*25.4-210)<1 and abs(p.rect.height/72*25.4-297)<1
        count = min(8, total-i*8)
        for j in range(count):
            assert f"{i*8+j+1:02d} / {total}" in text
        counts.append(count)
        if i in (0, len(doc)-1):
            p.get_pixmap(matrix=pymupdf.Matrix(1.1,1.1),alpha=False).save(out / f"print-sheet-{i+1}.png")
    result = {"frames_observed":len(seen),"six_manual_wraps":True,"mobile_touch_cue":"I KEPT","keyboard_home_end":True,"reduced_motion":True,"auto_end_and_forward_return":True,"pdf_pages":len(doc),"cards_per_page":counts,"pdf_size_points":list(doc[0].rect)[2:],"delay_readable_ticks":[3,0,7],"printed_words_equal_screen":True,"download_and_rerender_text_match":True,"browser_errors":errors}
    print(json.dumps(result,ensure_ascii=False,indent=2))
