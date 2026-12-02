"""从本地静态服务器实际试玩，导出浏览器截图。"""
import functools
import json
import os
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence"

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def play(page, url):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    expect(page.locator("#name")).to_have_text("苔门初水")
    page.screenshot(path=OUT / "desktop.png", full_page=True, animations="disabled")
    page.locator("#hint").click()
    expect(page.locator("#feedback")).to_contain_text("先开 1 号闸")
    page.keyboard.press("1")
    expect(page.locator("#garden")).to_have_attribute("aria-label", "泉池现有5格，目标5格。苔池现有5格，目标3格。荷池现有0格，目标2格")
    page.reload()
    expect(page.locator("#budget")).to_contain_text("4 / 5")
    page.keyboard.press("z")
    expect(page.locator("#budget")).to_contain_text("5 / 5")
    page.locator("#exact").click()
    page.keyboard.press("2")
    page.keyboard.press("1")
    expect(page.locator("#feedback")).to_contain_text("步数已尽")
    page.locator("#undo").click()
    page.locator("#hint").click()
    expect(page.locator("#feedback")).to_contain_text("撤一步")
    page.locator("#reset").click()
    page.locator("#confirmReset").click()
    expect(page.locator("#budget")).to_contain_text("2 / 2")
    oracle = json.loads((OUT / "v0-oracle.json").read_text())
    counts = []
    for level in oracle:
        for g in level["最短闸序"]:
            page.locator(f"#gate{g-1}").click()
        expect(page.locator("#feedback")).to_contain_text("本庭通关")
        counts.append(level["最优步数"])
        if level["庭"] == 4:
            page.screenshot(path=OUT / "four-pools.png", full_page=True, animations="disabled")
        if level["庭"] == 1:
            page.locator("#replay").click()
            expect(page.locator("#feedback")).to_contain_text("初始水位")
            page.locator("#nextFrame").click()
            page.locator("#nextFrame").click()
            expect(page.locator("#feedback")).to_contain_text("第 2 步")
            page.locator("#prevFrame").click()
            page.locator("#endReplay").click()
            expect(page.locator("#feedback")).to_contain_text("本庭通关")
        page.locator("#advance").click()
    expect(page.locator("#dialog")).to_be_visible()
    expect(page.locator(".garden-list button").filter(has_text="已通")).to_have_count(8)
    page.locator("#close").click()
    page.reload()
    expect(page.locator("#session")).to_contain_text("已通 8 / 8")
    assert not errors, errors
    return counts

def mobile_test(browser, url):
    mobile = browser.new_context(viewport={"width":390, "height":844}, device_scale_factor=1,
                                 is_mobile=True, has_touch=True, reduced_motion="reduce", locale="zh-CN")
    page = mobile.new_page()
    page.goto(url)
    expect(page.locator("#gate0")).to_be_visible()
    page.screenshot(path=OUT / "mobile.png", full_page=True, animations="disabled")
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.locator("#gate0").tap()
    page.locator("#gate1").tap()
    expect(page.locator("#feedback")).to_contain_text("本庭通关")
    page.locator("#advance").tap()
    page.locator("#rules").tap()
    expect(page.locator("#dialogTitle")).to_have_text("开闸手册")
    page.locator("#close").tap()
    page.locator("#map").tap()
    page.locator('[data-level="7"]').tap()
    expect(page.locator("#name")).to_have_text("归水八方")
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    mobile.close()

if __name__ == "__main__":
    handler=functools.partial(Quiet,directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1",0),handler) as server, sync_playwright() as api:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        url=f"http://127.0.0.1:{server.server_port}/"
        executable=os.environ.get("CHROMIUM") or shutil.which("chromium")
        browser=api.chromium.launch(executable_path=executable,headless=True,
                                    args=["--disable-dev-shm-usage","--disable-background-networking"])
        desktop=browser.new_context(viewport={"width":1360,"height":900},locale="zh-CN")
        counts=play(desktop.new_page(),url)
        mobile_test(browser,url)
        report={"浏览器":browser.version,"桌面":[1360,900],"手机":[390,844],"精算八庭实玩步数":counts,
                "通过":["刷新恢复","撤销","步尽失败","重开","最优提示","逐帧回看","八庭通关记录","触屏通关","小屏无横向溢出","减少动态"]}
        (OUT/"v1-browser.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps(report,ensure_ascii=False))
        browser.close()
        server.shutdown()
