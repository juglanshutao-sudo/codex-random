"""Exercise both seats, replay and disk import in a real Chromium tab."""
import argparse
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, required=True)
out = parser.parse_args().out.resolve()
out.mkdir(parents=True, exist_ok=True)
names = ["朱红", "金黄", "靛蓝"]
pairs = [[0, 1], [0, 2], [1, 2]]
moves = [(7, [0, 2], 2), (4, [0, 1], 1), (8, [0], 0), (11, [0], 0), (12, [0, 1], 1), (13, [0, 1], 0)]

class QuietHTTP(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHTTP, directory=ROOT)) as server, sync_playwright() as pw, TemporaryDirectory() as td:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/index.html"
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    pg = browser.new_page(viewport={"width": 1280, "height": 840}, device_scale_factor=1)
    errors = []
    pg.on("pageerror", lambda exc: errors.append(str(exc)))
    pg.goto(url)
    pg.evaluate("document.fonts.ready")
    pg.locator("#rules").click()
    expect(pg.locator("dialog")).to_contain_text("每人整局可用一次封印")
    pg.keyboard.press("Escape")
    pg.get_by_text("求解提示", exact=True).click()
    expect(pg.locator("dialog")).to_contain_text("已搜索至终局")
    pg.keyboard.press("Escape")
    pg.locator("#board [data-k]").first.focus()
    pg.keyboard.press("Enter")
    pg.get_by_text("重选位置").click()
    for i, (k, offer, color) in enumerate(moves):
        pg.locator(f"[data-k='{k}']").click()
        if len(offer) == 1:
            pg.get_by_text("改用封印", exact=False).click()
            if i == 2:
                pg.locator(".turn").screenshot(path=out / "seal.png")
        else:
            pg.locator("#controls .option").nth(pairs.index(offer)).click()
            if i == 0:
                pg.reload()
                expect(pg.locator("#turnTag")).to_have_text("玩家 B 定色")
                pg.locator(".turn").screenshot(path=out / "answer.png")
        pg.locator("#controls .option").nth(offer.index(color) if len(offer) == 2 else color).click()
        if i == 3:
            pg.locator("[data-k='12']").click()
            pg.screenshot(path=out / "desktop.png")
            pg.set_viewport_size({"width":390,"height":844})
            pg.screenshot(path=out / "mobile.png",full_page=True)
            assert pg.evaluate("document.documentElement.scrollWidth === innerWidth")
            pg.set_viewport_size({"width":1280,"height":840})
    expect(pg.locator("#turnTitle")).to_have_text("玩家 A 获胜")
    expect(pg.locator("#instruct")).to_contain_text("4 比 3")
    pg.screenshot(path=out / "terminal.png")
    pg.get_by_text("从头回放",exact=True).click()
    for n in range(6):
        pg.get_by_text("下一手 →").click()
    expect(pg.get_by_text("下一手 →")).to_be_disabled()
    expect(pg.locator(".ownership")).to_have_count(7)
    pg.get_by_text("← 上一手").click()
    expect(pg.locator(".ownership")).to_have_count(6)
    pg.get_by_text("返回对局").click()
    with pg.expect_download() as dl:
        pg.locator("#save").click()
    data_path = out / "match.json"
    dl.value.save_as(data_path)
    data = json.loads(data_path.read_text())
    assert len(data["moves"]) == 6
    invalid = Path(td) / "bad.json"
    bad = json.loads(data_path.read_text())
    bad["moves"][1]["k"] = bad["moves"][0]["k"]
    invalid.write_text(json.dumps(bad))
    pg.locator("#file").set_input_files(invalid)
    expect(pg.locator("#notice")).to_contain_text("读入失败")
    expect(pg.locator("#turnTitle")).to_have_text("玩家 A 获胜")
    pg.get_by_role("button",name="新开棋局").click()
    pg.locator("#chooseSize").select_option("4")
    pg.locator("#chooseMode").select_option("cpu")
    pg.get_by_text("开始棋局").click()
    cpu_controls = []
    for _ in range(20):
        tag = pg.locator("#turnTag").inner_text()
        cpu_controls.append(tag)
        if "终局" in tag:
            break
        if tag == "电脑行动":
            pg.wait_for_function("document.querySelector('#turnTag').textContent !== '电脑行动'")
        elif tag == "玩家 A 提案":
            pg.locator("#board [data-k]").first.click()
            pg.locator("#controls .option").first.click()
        else:
            pg.locator("#controls .option").first.click()
    expect(pg.locator("#turnTag")).to_have_text("终局结算")
    cpu_result = pg.locator("#instruct").inner_text()
    pg.locator("#file").set_input_files(data_path)
    expect(pg.locator("#notice")).to_contain_text("已读入 6 手")
    pg.reload()
    expect(pg.locator("#instruct")).to_contain_text("4 比 3")
    # Fresh handheld viewport, a genuine touch gesture, and maximum board density.
    mob = browser.new_page(viewport={"width":360,"height":740},is_mobile=True,has_touch=True)
    mob.goto(url)
    mob.locator("#new").tap()
    mob.locator("#chooseSize").select_option("7")
    mob.get_by_text("开始棋局").tap()
    expect(mob.locator("#board [data-k]")).to_have_count(15)
    mob.locator("#board [data-k]").first.tap()
    mob.locator("#controls .option").first.tap()
    expect(mob.locator("#turnTag")).to_have_text("玩家 B 定色")
    assert mob.evaluate("document.documentElement.scrollWidth === innerWidth")
    mob.emulate_media(media="print")
    expect(mob.locator(".print-rules")).to_be_visible()
    expect(mob.locator("aside")).not_to_be_visible()
    assert not errors, errors
    report = {"browser":browser.version,"local_game":"A 4–3 B / 6 moves / 7 faces","cpu_game":cpu_result,"cpu_turns":cpu_controls,"checks":["keyboard selection","reload midway through offer","two seals","two simultaneous faces","six-step replay","rewind score","download + reopen","invalid move recovery","360px touch on N=7","print stylesheet shows rules and hides controls"],"page_errors":errors}
    (out/"browser.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False))
    browser.close()
