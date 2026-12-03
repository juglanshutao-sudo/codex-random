"""Optional browser check for the exported demo, with reproducible screenshots."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import shutil
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent


def verify(browser, size, screenshots, url):
    width, height = size
    page = browser.new_page(viewport={"width": width, "height": height}, accept_downloads=True)
    bundle = ROOT / "evidence/studio"
    page.goto(url)
    page.locator('#cue-list a[href="#C0004"]').focus()
    page.keyboard.press("Enter")
    active = page.locator(".panel.active")
    expect(active.locator("h2")).to_have_text("录音结束。")
    for text in ("8001/500 s", "00:00:16.002", "10001/500 s", "00:00:20.002"):
        assert text in active.inner_text()
    prior = active.get_by_role("link", name="顺序前驱 · 终点 div #headphones")
    prior.click()
    expect(active.locator("h2")).to_have_text("div #headphones")
    determining = active.get_by_role("link", name="决定组终点的子项 C0003 · 右侧耳机")
    assert determining.is_visible()
    if width < 760:
        active.evaluate("el => el.scrollIntoView({block:'start'})")
        page.screenshot(path=screenshots / "mobile.png")
    determining.click()
    expect(active.locator("h2")).to_have_text("右侧耳机")
    assert "7751/500 s" in active.inner_text()
    page.go_back()
    page.go_back()
    expect(active.locator("h2")).to_have_text("录音结束。")
    if width >= 760:
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=screenshots / "desktop.png")
    active.get_by_role("link", name="祖先上界 · 终点 div #studio").click()
    expect(active.locator("h2")).to_have_text("div #studio")
    assert "dur=8s" in active.inner_text()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    active.get_by_role("link", name="返回字幕目录").click()
    with page.expect_download() as download:
        page.get_by_role("link", name="下载 WebVTT").click()
    assert download.value.path().read_bytes() == (bundle / "subtitles.vtt").read_bytes()
    print(f"{width}×{height} · Enter 选 C0004 → 前驱 → C0003 → 返回两次 → 父界 #studio → 目录 → 下载字节一致，无横向溢出")
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("screenshots", type=Path, help="截图输出目录")
    args = parser.parse_args()
    args.screenshots.mkdir(exist_ok=True, parents=True)
    handler = partial(SimpleHTTPRequestHandler, directory=ROOT / "evidence/studio")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        with sync_playwright() as p:
            with p.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"]) as browser:
                for size in ((1280, 900), (375, 812)):
                    verify(browser, size, args.screenshots, f"http://127.0.0.1:{server.server_port}/")
        server.shutdown()
