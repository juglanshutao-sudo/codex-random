"""Check a damaged URL, the same damaged file, and a real opening capture."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import sys
import json
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
@contextmanager
def local_site():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()

with local_site() as site, sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    page = b.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
    page.goto(site + "/index.html#replay=%7B")
    fragment = page.locator("#body").inner_text()
    page.locator("#close").click()
    page.locator("#files").click()
    page.locator("input[type=file]").set_input_files(
        {"name": "broken.json", "mimeType": "application/json", "buffer": b"{"})
    notice = page.get_by_role("alert")
    expect(notice).not_to_be_empty()
    print("Broken fragment:", fragment)
    file_error=notice.inner_text()
    print("Broken file:", file_error)
    page.locator("#close").click()
    page.locator("#hand").get_by_role("button", name="木桨7").click()
    page.locator("#table").get_by_role("button", name="金币7").click()
    page.locator("#commit").click()
    scores = page.locator("#score").inner_text()
    print("Score after opening capture:", scores.replace("\n", " / "))
    if "--baseline" not in sys.argv:
        assert "JSON 结构不完整或有误" in fragment
        assert "JSON 结构不完整或有误" in file_error
        assert "金币七" in scores and "四花权重" in scores
        assert "你已收" in scores
    if "--review-replay" in sys.argv:
        out = ROOT / "evidence" / "v3"
        out.mkdir(exist_ok=True)
        page.goto(site + "/demo.html")
        page.get_by_role("link", name="打开逐手回放 →").click()
        expect(page.locator("#phase")).to_contain_text("0 / 36")
        page.get_by_role("button", name="定位棋谱").tap()
        expect(page.get_by_role("button", name="第 1 手 · 收金币七")).to_be_visible()
        page.get_by_role("button", name="第 26 手 · 扫桌").tap()
        expect(page.locator("#phase")).to_contain_text("26 / 36")
        page.get_by_role("button", name="推演此手").tap()
        expect(page.locator("#body")).to_contain_text("收 木桨6＋木桨1")
        expect(page.locator("#body")).to_contain_text("扫桌加 1 分")
        page.get_by_role("combobox", name="推演手牌").select_option(label="宝剑2")
        expect(page.locator("#body")).to_contain_text("余桌点和 9")
        expect(page.locator("#body")).to_contain_text("对手若有 9")
        page.screenshot(path=out/"alternate.png")
        page.locator("#close").tap()
        expect(page.locator("#phase")).to_contain_text("26 / 36")
        page.get_by_role("button", name="定位棋谱").tap()
        page.get_by_role("combobox", name="选择手数").select_option("0")
        page.get_by_role("button", name="跳到此手").tap()
        expect(page.locator("#phase")).to_contain_text("0 / 36")
        expect(page.get_by_role("button", name="推演此手")).to_be_disabled()
        page.get_by_role("button", name="定位棋谱").tap()
        page.get_by_role("button", name="第 36 手 · 余牌归集、终局").tap()
        page.get_by_role("button", name="推演此手").tap()
        expect(page.locator("#body")).to_contain_text("余牌 宝剑9、宝剑6、酒杯1 归你")
        assert page.evaluate("document.documentElement.scrollWidth===window.innerWidth")
        page.locator("#close").click()
        page.locator("#files").click()
        sample=json.loads((ROOT/"evidence/full-deal.json").read_text())
        sample["moves"]=sample["moves"][:2]
        page.locator("input[type=file]").set_input_files(
            {"name": "partial.json", "mimeType": "application/json", "buffer": json.dumps(sample).encode()})
        expect(page.locator("#phase")).to_contain_text("0 / 2")
        page.get_by_role("button", name="定位棋谱").click()
        assert page.get_by_role("combobox", name="选择手数").locator("option").count()==3
        expect(page.get_by_role("button", name="第 36 手 · 余牌归集、终局")).to_have_count(0)
        page.get_by_role("button", name="第 1 手 · 收金币七").click()
        page.get_by_role("button", name="推演此手").click()
        expect(page.locator("#body")).to_contain_text("收 金币7")
        print("Partial 2-move import: choices 0..2, no phantom final, first move found and compared: PASS")
        print("Demo replay: event anchors 1, 26, 36; turn 26 sword 7 sweeps, alternative sword 2 leaves 9; returns to original frame; arbitrary opening seek; final leftovers: PASS")
    b.close()
