"""Run from project root. Requires Playwright and Chromium (or CHROMIUM_PATH)."""
import os
import shutil
import threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=root)) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    exe = os.getenv("CHROMIUM_PATH") or shutil.which("chromium")
    browser = pw.chromium.launch(executable_path=exe, args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1440, "height": 1040}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    assert page.locator("#count").inner_text() == "2 个答案"
    assert page.locator("#models button").count() == 2
    page.locator("#models button").nth(1).click()
    assert page.locator("#verdict strong").inner_text() == "是稳定模型"
    page.locator("#save").click()
    page.reload()
    assert "已恢复" in page.locator("#saveState").inner_text()
    assert page.locator('#atoms button[data-atom="dispatch"]').get_attribute("aria-pressed") == "true"
    page.screenshot(path=str(root / "evidence/desktop.png"), full_page=True)
    page.locator('#atoms button[data-atom="dispatch"]').click()
    assert "漏选" in page.locator("#trace").inner_text()
    page.locator("#example").select_option("odd")
    assert "0 个答案" == page.locator("#count").inner_text()
    page.locator("#example").select_option("empty")
    assert page.locator("#models button").inner_text().endswith("∅")
    page.locator("#source").fill("A: not.")
    assert page.locator("#models button").count() == 0
    page.locator("#solve").click()
    assert "第 1 行" in page.locator("#error").inner_text()
    page.locator("#source").fill("\n".join(f"a{i}." for i in range(13)))
    page.locator("#solve").click()
    assert "超出上限" in page.locator("#count").inner_text()
    assert page.locator("#atoms button").count() == 13
    page.locator("#example").select_option("lecture")
    page.locator('#atoms button[data-atom="q"]').click()
    page.locator('#atoms button[data-atom="p"]').click()
    page.set_viewport_size({"width":390,"height":844})
    page.locator("#save").click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert "无支撑" in page.locator("#trace").inner_text()
    page.screenshot(path=str(root / "evidence/mobile.png"),full_page=True)
    page.locator("#source").focus()
    page.keyboard.press("Tab")
    assert page.locator("#solve").evaluate("e => e === document.activeElement")
    assert not errors, errors
    print("Chromium",browser.version,"desktop 1440x1040; mobile 390x844.")
    print("PASS two answers, selected model replay, save/reload, failure witness, no/empty models, stale result cleared, line error, 13-atom candidate mode, mobile overflow and keyboard focus.")
    browser.close()
