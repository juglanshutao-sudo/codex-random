"""Exercise the local static game in Chromium and regenerate the evidence."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json
import os
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

project = Path(__file__).resolve().parents[1]
out = project / "evidence"
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=project))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
outside = []


def local_only(route):
    if urlsplit(route.request.url).hostname == "127.0.0.1":
        return route.continue_()
    outside.append(route.request.url)
    route.abort()


errors = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"),
                                 args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1366, "height": 868}, reduced_motion="reduce")
    page.on("pageerror", lambda ex: errors.append(str(ex)))
    page.context.route("http**://**/*", local_only)
    page.goto(url)
    assert page.locator("#undo").is_disabled() and page.locator("#review").is_disabled()
    page.keyboard.press("Tab")
    assert page.locator("#rules").evaluate("el => el === document.activeElement")
    page.keyboard.press("Enter")
    assert page.locator("dialog").is_visible() and page.locator(".queue span").count() == 12
    page.keyboard.press("Escape")
    assert page.locator("#rules").evaluate("el => el === document.activeElement")
    page.screenshot(path=out / "desktop.png", full_page=True)
    assert "D1 → C2" in page.locator(".consequence").inner_text()
    page.keyboard.press("2")
    assert "受阻" in page.locator(".consequence").inner_text()
    page.keyboard.press("Space")
    page.wait_for_function("document.querySelector('#turn b').textContent==='03'")
    page.reload()
    assert page.locator("#turn b").inner_text() == "03"
    page.locator("#undo").click()
    assert page.locator("#turn b").inner_text() == "01"
    # Reproduce a winning transcript against the actual computer via button clicks.
    for turn, k in enumerate([1,0,0,1,1,0]):
        page.locator(f"#card{k}").click()
        page.locator("#commit").click()
        if turn < 5:
            page.wait_for_function(f"document.querySelector('#turn b').textContent==='{2*turn+3:02}'")
    assert page.locator("#deskTitle").inner_text() == "朱方胜出"
    assert page.locator("#turn b").inner_text() == "11"
    page.locator("#viewEnd").click()
    page.locator("#prev").click()
    assert "10 / 11" in page.locator(".reviewnav").inner_text()
    page.screenshot(path=out / "replay.png")
    page.keyboard.press("Escape")
    page.locator("#setup").click()
    page.locator('input[value="duo"]').check()
    page.locator("#config button").click()
    for k in range(8):
        page.keyboard.press("2")
        page.keyboard.press("Space")
    page.keyboard.press("1")
    assert "自走进站" not in page.locator(".hint").inner_text()
    page.keyboard.press("2")
    assert "自走进站" in page.locator(".hint").inner_text() and "不借出" in page.locator(".hint").inner_text()
    page.screenshot(path=out / "winning-preview.png")
    page.keyboard.press("Space")
    page.locator("#viewEnd").click()
    saved_record = page.evaluate("localStorage.getItem('borrowed-stride.v1')")
    assert "自走进站" in page.locator("#branch-actual").inner_text()
    assert "受阻" in page.locator("#branch-other").inner_text()
    page.locator("#branch-other").click()
    assert page.locator("#branch-other").get_attribute("aria-pressed") == "true"
    assert "如果" in page.locator(".mini-map svg").get_attribute("aria-label")
    assert page.evaluate("localStorage.getItem('borrowed-stride.v1')") == saved_record
    page.screenshot(path=out / "replay.png")
    page.keyboard.press("Escape")
    page.reload()
    assert page.locator("#deskTitle").inner_text() == "朱方胜出"
    for choices,reason in [("000000000000","末班钟响"),("00000011010","借步进站")]:
        page.locator("#setup").click()
        page.locator("#config button").click()
        for i,choice in enumerate(choices):
            page.keyboard.press(str(int(choice)+1))
            if i==len(choices)-1:
                assert reason in page.locator(".hint").inner_text()
            page.keyboard.press("Space")
        assert page.locator(".endcard h3").inner_text()==reason
    page.locator("#setup").click()
    page.get_by_text("钟楼街",exact=False).last.click()
    page.get_by_text("双人同屏对弈",exact=True).click()
    page.get_by_text("开始新局",exact=False).click()
    page.locator("#commit").click()
    assert page.locator("#phase").inner_text() == "蓝方回合"
    assert page.locator("#modeLabel").inner_text().startswith("双人")
    page.evaluate("localStorage.setItem('borrowed-stride.v1','broken')")
    page.reload()
    assert "存档无法读取" in page.locator("#save").inner_text()
    assert page.locator("#turn b").inner_text() == "01"
    page.screenshot(path=out / "storage-recovery.png", full_page=True)
    phone = browser.new_context(viewport={"width":390,"height":844},is_mobile=True,
                                device_scale_factor=1,has_touch=True,reduced_motion="reduce")
    phone.route("http**://**/*", local_only)
    mobile = phone.new_page()
    mobile.on("pageerror", lambda ex: errors.append(str(ex)))
    mobile.goto(url)
    mobile.locator("#card1").tap()
    assert mobile.locator("#card1").get_attribute("aria-pressed") == "true"
    assert mobile.evaluate("document.documentElement.scrollWidth<=innerWidth")
    mobile.evaluate("scrollTo(0,0)")
    mobile.screenshot(path=out / "mobile.png", full_page=True)
    mobile.locator("#rules").tap()
    assert mobile.locator("dialog").is_visible()
    mobile.locator("#close").tap()
    mobile.locator("#commit").tap()
    mobile.wait_for_function("document.querySelector('#turn b').textContent==='03'")
    mobile.locator("#review").tap()
    mobile.locator("#prev").tap()
    assert "蓝方胜" in mobile.locator("#branch-other").inner_text()
    assert "平局" in mobile.locator("#branch-actual").inner_text()
    mobile.locator("#branch-other").tap()
    assert mobile.locator("dialog").evaluate("el=>el.scrollWidth<=el.clientWidth")
    mobile.screenshot(path=out / "replay-mobile.png")
    result = {"chromium":browser.version,"offline":"local loopback HTTP only","desktop":"1366x868","mobile":"390x844 touch emulation","reduced_motion":True,"keyboard":"Tab, Enter, Escape, 2 and Space","full_solo":"red wins on move 11","replay":"turn 9 immediate win and the unchosen blocked move, turn 1 divergent optimal outcomes in touch replay; archive unchanged","preview_endings":["自走进站","借步进站","末班钟响"],"undo":"entire solo pair","restored":True,"invalid_storage":"recovered","local_duo":"blue turn after first move","page_errors":errors,"external_requests":outside}
    assert not errors and not outside
    report = json.dumps(result, ensure_ascii=False, indent=2)
    (out / "browser.json").write_text(report + "\n", encoding="utf-8")
    print(report)
    browser.close()
