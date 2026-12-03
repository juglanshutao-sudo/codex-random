"""离线浏览器回归。可选目录参数接收截图，不覆盖源码。"""
import json
import sys
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if out:
    out.mkdir(parents=True, exist_ok=True)
def shot(page, name):
    if out:
        page.screenshot(path=str(out / (name + ".png")), full_page=True)

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    def cell(name):
        page.locator('[data-pos="'+name+'"]').click()
    cell("b8")
    assert page.locator(".landing").count() == 3
    shot(page,"desktop")
    def offered():
        rings = set(page.locator(".landing").evaluate_all("(cells)=>cells.map(c=>c.dataset.pos)"))
        spoken = set(page.locator('#grid button[aria-label$=" 可落"]').evaluate_all("(cells)=>cells.map(c=>c.dataset.pos)"))
        assert rings == spoken, (rings, spoken)
        return rings
    direction = page.get_by_role("button", name="竖线 2", exact=True)
    direction.click()
    assert offered() == {"b6"}
    cell("h8")
    assert page.locator("#action .primary").count() == 0
    page.locator('[data-pos="h8"]').press("Enter")
    assert page.locator("#action .primary").count() == 0
    cell("b6")
    assert "b8→b6" in page.locator("#action").inner_text()
    direction.click()
    assert offered() == {"b6", "d6", "h8"}
    page.locator('[data-pos="h8"]').press("Enter")
    assert "b8→h8" in page.locator("#action").inner_text()
    page.locator("#scene").select_option("beacon")
    cell("e4")
    cell("e7")
    page.get_by_text("移标前后对方行棋路线",exact=False).click()
    assert "c7→c3" in page.locator("#action").inner_text()
    page.locator("#forecast summary").click()
    page.wait_for_selector(".forecast-cards")
    assert "留标 4 格，移标 3 格" in page.locator("#forecast").inner_text()
    assert page.locator("#step").inner_text()=="0 / 0 手"
    shot(page,"decision")
    page.get_by_role("button",name="落子 · 移标至 e4").click()
    assert page.locator('[data-pos="e4"] .buoy').count() == 1
    page.locator("#prev").click()
    assert page.locator('[data-pos="c2"] .buoy').count() == 1
    page.locator("#next").click()
    page.reload()
    assert "朱方行棋" in page.locator("#turn").inner_text()
    page.locator("#scene").select_option("openlane")
    cell("a5")
    cell("b4")
    page.locator("#forecast summary").click()
    page.wait_for_selector(".forecast-cards")
    assert "留标 3 格，移标 4 格" in page.locator("#forecast").inner_text()
    page.get_by_role("button",name="落子 · 移标至 a5").click()
    cell("a2")
    cell("a6")
    page.get_by_role("button",name="落子 · 保留潮标").click()
    assert "朱方" in page.locator("#turn").inner_text() and "八邻合队" in page.locator("#help").inner_text()
    page.locator("#scene").select_option("full")
    record = json.loads((root/"evidence/full-game.json").read_text())
    for m in record["moves"]:
        cell(m["from"])
        cell(m["to"])
        page.get_by_role("button",name="落子 · "+("移标至 "+m["from"] if m["shift"] else "保留潮标")).click()
    assert "靛方" in page.locator("#turn").inner_text()
    assert "八邻合队" in page.locator("#help").inner_text()
    page.get_by_role("button",name="再开一局").click()
    page.locator("#mode").select_option("ai")
    cell("b8")
    cell("b6")
    page.get_by_role("button",name="落子 · 保留潮标").click()
    page.wait_for_function("document.getElementById('step').textContent === '2 / 2 手'")
    page.locator("#undo").click()
    assert page.locator("#step").inner_text()=="0 / 0 手"
    page.set_viewport_size({"width":390,"height":844})
    cell("d8")
    shot(page,"narrow")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#rules").click()
    assert page.locator("#manual").is_visible()
    page.keyboard.press("Escape")
    assert not errors, errors
    print("Chromium 1280×900, 390×844；落点筛选鼠标与键盘一致、两道反向胜着证明、移标差集、回看恢复、55 手标准终局、AI 撤着、窄屏与规则弹窗通过")
    browser.close()
