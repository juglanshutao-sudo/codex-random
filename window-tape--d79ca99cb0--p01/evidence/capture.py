"""Run from any directory. Requires Playwright and system Chromium."""
from pathlib import Path
import os
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=root)) as server, sync_playwright() as p:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1440,"height":1000}, device_scale_factor=1)
    errors=[]
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    page.evaluate("document.fonts.ready")
    assert page.locator("#terms").inner_text()=="416"
    captures=root/"evidence"/"current"
    captures.mkdir(exist_ok=True)
    page.screenshot(path=captures/"desktop.png", full_page=True)
    page.locator("#next").focus()
    page.keyboard.press("Enter")
    assert "2 /" in page.locator("#step-count").inner_text()
    page.select_option("#profile","spikes")
    assert page.locator("#terms").inner_text()=="312"
    page.select_option("#shift","8")
    assert page.locator("#terms").inner_text()=="478"
    page.locator('[data-policy=even]').click()
    assert page.locator("#terms").inner_text()=="354"
    # Same spike profile, offset 8, K=W=4 and even partition for both windows.
    assert "等距快照（354 项）" in page.locator("#minimum").inner_text()
    def verify_window(index):
        block=3-(index-1)//4
        end=16*(block+1)-4*((index-1)%4)
        start=16*block
        lo=end-4
        replay=list(range(start,end-1))
        adjoint=list(range(lo,end))
        def marked(selector):
            return page.locator(selector).evaluate_all("(els)=>els.map(e=>Array.from(e.parentElement.children).indexOf(e))")
        assert marked("#replay-bars .replay")==replay
        assert marked("#window-bars .active")==adjoint
        terms=sum(16 if i%9==2 else 1 for i in replay)
        note=page.locator("#step-note").inner_text()
        assert f"重算阶段 {start} → {end-2}" in note
        assert f"求导阶段 {end-1} → {lo}" in note
        assert f"本窗 {terms} 项 / 全程 354 项" in note
        print("window",index,note)
    page.locator("#step").focus()
    page.keyboard.press("Home")
    assert page.locator("#prev").is_disabled()
    for _ in range(8):
        page.keyboard.press("ArrowRight")
    verify_window(9)
    page.screenshot(path=captures/"mid.png",full_page=True)
    page.set_viewport_size({"width":390,"height":844})
    page.keyboard.press("End")
    assert page.locator("#next").is_disabled()
    verify_window(16)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=captures/"mobile-last.png",full_page=True)
    page.locator('[data-policy=optimal]').click()
    assert "增加" in page.locator("#advantage").inner_text()
    assert "loss" in page.locator("#advantage").get_attribute("class")
    assert "等距快照（354 项）" in page.locator("#minimum").inner_text()
    page.select_option("#shift","0")
    page.get_by_role("button",name="加载 5 个快照和 3 个窗口槽").click()
    assert page.locator("#terms").inner_text()=="293"
    assert page.locator("#k").input_value()=="5" and page.locator("#w").input_value()=="3"
    assert "实测最低 5 + 3" in page.locator("#budget-summary").inner_text()
    page.select_option("#budget","12")
    assert page.locator("#allocations tr").count()==11
    page.select_option("#profile","terminal")
    assert "128" in page.locator("#cost-scale").inner_text()
    page.select_option("#k","16")
    page.select_option("#w","1")
    page.locator("#step").focus()
    page.keyboard.press("End")
    assert "无需重算" in page.locator("#step-note").inner_text()
    assert page.locator("#replay-bars .replay").count()==0
    assert not errors, errors
    print("Chromium",browser.version, "1440×1000 / 390×844; selection, endpoints, keyboard, lowest measured, zero replay, budget row loading and mobile layout passed")
    browser.close()
