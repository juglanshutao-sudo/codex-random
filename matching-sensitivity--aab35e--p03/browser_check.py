"""Real browser interactions; run on a machine with Playwright and Chromium."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


def run(out, executable):
    out.mkdir(exist_ok=True,parents=True)
    server = subprocess.Popen([sys.executable,str(ROOT/"serve.py"),"--port","0"],
                              stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
    try:
        url = server.stdout.readline().strip()
        if not url:
            raise RuntimeError("无法打开本地环回服务。")
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=executable,args=["--no-sandbox"])
            results = []
            for width,height in [(1280,850),(390,844)]:
                page = browser.new_page(viewport={"width":width,"height":height})
                errors = []
                page.on("pageerror",lambda e: errors.append(str(e)))
                page.goto(url)
                page.get_by_text("可完成交接 · 班次保全").wait_for()
                page.locator('[data-edge="0,0"]').click()
                page.get_by_text("3 人",exact=True).wait_for()
                assert page.locator(".moves li").count() == 3
                page.get_by_text("查看最短交替路径（5 条资格边）").click()
                assert page.locator(".proof ol li").count() == 5
                assert page.locator("#rescued").inner_text() == "5 / 6"
                if width<500:
                    page.evaluate("window.scrollTo(0,0)")
                page.screenshot(path=out/f"board-{width}.png",full_page=width<500)
                page.locator('[data-edge="5,5"]').click()
                assert page.get_by_text("最小顶点覆盖证书").is_visible()
                assert "6 → 5" in page.locator("#decision").inner_text()
                page.screenshot(path=out/f"loss-{width}.png")
                page.locator('[data-edge="0,1"]').click()
                assert page.get_by_text("原指派即证书").is_visible()
                page.select_option("#family","random")
                page.locator("#added").focus()
                page.keyboard.press("End")
                page.wait_for_function("document.getElementById('critical').textContent === '0 / 36'")
                page.keyboard.press("Home")
                page.wait_for_function("document.getElementById('critical').textContent === '6 / 6'")
                page.select_option("#family","cohort-before")
                page.wait_for_function("document.getElementById('rescued').textContent === '2 / 4'")
                page.select_option("#family","cohort-after")
                page.wait_for_function("document.getElementById('rescued').textContent === '4 / 4'")
                assert "平均成本 3 人" in page.locator("#paired").inner_text()
                for kind,cost,pathlen in (("ring",6,11),("pairs",2,3)):
                    page.select_option("#family",kind)
                    page.wait_for_function("document.getElementById('critical').textContent === '0 / 12'")
                    page.locator("#decision").get_by_text(str(cost)+" 人",exact=True).wait_for()
                    page.locator('[data-edge="0,0"]').click()
                    page.locator("#decision").get_by_text(str(cost)+" 人",exact=True).wait_for()
                    assert page.locator(".moves li").count() == cost
                    assert str(pathlen)+" 条资格边" in page.locator(".proof summary").inner_text()
                    assert page.locator("#contrast").is_visible()
                    if kind=="ring":
                        page.screenshot(path=out/f"structure-{width}.png",full_page=True)
                page.select_option("#family","spare")
                page.wait_for_function("document.getElementById('size').textContent === '2 岗'")
                page.locator('[data-edge="0,0"]').focus()
                page.keyboard.press("Enter")
                assert page.get_by_text("禾：候补 → 接收（接班）").is_visible()
                assert page.locator("#added").is_disabled()
                page.locator("#before").click()
                assert page.locator("#before").get_attribute("aria-pressed") == "true"
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not errors,errors
                results.append({"viewport":[width,height],"page_errors":errors})
                page.close()
            version = browser.version
            browser.close()
            return {"chromium":version,"results":results}
    finally:
        server.terminate()
        server.wait(timeout=5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=ROOT/"evidence"/"screens")
    parser.add_argument("--chromium",default=shutil.which("chromium") or shutil.which("google-chrome"))
    args = parser.parse_args()
    print(json.dumps(run(args.out,args.chromium),ensure_ascii=False,indent=2))
