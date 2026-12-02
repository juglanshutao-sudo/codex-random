"""Exercise the user interface in real Chromium and validate the printed geometry."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import argparse
import json
import os
import shutil
import tempfile
from pathlib import Path

import fitz
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
example = json.loads((ROOT / "examples/码头的末班船.json").read_text())


def check_pdf(path,work):
    pdf = fitz.open(path)
    assert len(pdf) == 3
    # Axis-aligned print rectangles. Fill interior pixels from the centre of each
    # cell in a cropped raster of its window + 1 mm margin. An open outline leaks.
    mm = 72 / 25.4
    pixels_per_mm = mm * 2
    # Compute the expected physical slot for each logical word independently.
    source_slots = {}
    row = 0
    for line in work["lines"]:
        for index in range(len(line)):
            source_slots[row*6+index] = len(source_slots)
        row += (len(line)+5)//6
    found = []
    for page_n, page in enumerate(pdf):
        assert abs(page.rect.width / mm - 210) < .6
        assert abs(page.rect.height / mm - 297) < .6
        if not page_n:
            assert work["title"] in page.get_text()
            continue
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), colorspace=fitz.csGRAY)
        raw = Image.frombytes("L", (pix.width, pix.height), pix.samples)
        ink = raw.point(lambda b: 0 if b < 190 else 255)
        mask = []
        for i in range(60):
            x = 15 + i % 6 * 30 + 3
            y = 67 + i // 6 * 15 + 4.5
            roi = ink.crop(tuple(round(p * pixels_per_mm) for p in (x-1, y-1, x+25, y+10)))
            ImageDraw.floodfill(roi, (roi.width//2, roi.height//2), 128)
            area = roi.histogram()[128] / pixels_per_mm**2
            if roi.getpixel((0, 0)) == 255:
                assert 198 < area < 219, (i,area)
                assert i in source_slots, ("unused print slot",i)
                mask.append(source_slots[i])
        assert mask == work["marks"][page_n-1], mask
        found.append(mask)
    common = sorted(set(found[0]) & set(found[1]))
    assert common == sorted(set(work["marks"][0]) & set(work["marks"][1]))
    return {"pages": len(pdf), "paper": "A4", "closed_window_indices_zero_based":found, "raster_overlap":common}


def save_download(page, button, dest):
    with page.expect_download() as wait:
        page.get_by_role("button", name=button, exact=True).click()
    wait.value.save_as(dest)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

with ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=str(ROOT))) as server, tempfile.TemporaryDirectory() as temp, sync_playwright() as p:
    Thread(target=server.serve_forever,daemon=True).start()
    url=f"http://127.0.0.1:{server.server_port}/"
    chromium = os.environ.get("CHROMIUM") or shutil.which("chromium")
    browser = p.chromium.launch(executable_path=chromium, args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width":1280,"height":840}, locale="zh-CN")
    errors = []
    page.on("pageerror", lambda e:errors.append(str(e)))
    page.goto(url)
    assert not page.locator("#file").is_visible()
    page.locator("#clear").click()
    assert page.locator(".word[aria-pressed=true]").count()==0
    page.locator("#undo").click()
    assert page.locator(".word[aria-pressed=true]").count()==11
    page.screenshot(path=out / "desktop.png", full_page=True)
    page.get_by_text("叠合对读",exact=True).click()
    assert page.locator("#readings .excerpt p").first.inner_text()=="那晚我看见了你举起的手。"
    page.screenshot(path=out / "overlap.png",full_page=True)
    page.pdf(path=out/"sample-a4.pdf", prefer_css_page_size=True, print_background=True)
    print_proof = check_pdf(out/"sample-a4.pdf",example)
    page.locator("#va").click()
    page.get_by_role("button",name="编写母文",exact=True).click()
    page.locator("#drafttitle").fill("潮痕")
    page.locator("#roleA").fill("守灯人")
    page.locator("#roleB").fill("返航人")
    page.locator("#source").fill("我 等 船。\n我 见 船。")
    page.get_by_text("应用母文",exact=True).click()
    assert page.locator(".word[aria-pressed=true]").count()==0
    for id_ in (0,1,2):page.locator(f"#word-{id_}").click()
    page.locator("#vb").click()
    assert page.locator(".word[aria-pressed=true]").count()==0
    for id_ in (2,3,4):page.locator(f"#word-{id_}").click()
    page.locator("#word-4").press("ArrowRight")
    assert page.locator("#word-5").evaluate("e=>e===document.activeElement")
    page.keyboard.press("Space")
    page.locator("#undo").click()
    assert page.locator("#word-5").get_attribute("aria-pressed")=="false"
    page.locator("#redo").click()
    page.locator("#vc").click()
    assert page.locator("#readings .excerpt p").first.inner_text()=="船。"
    file=Path(temp)/"work.json"
    save_download(page,"保存作品",file)
    exported=json.loads(file.read_text())
    assert exported["marks"]==[[0,1,2],[2,3,4,5]]
    transcript=Path(temp)/"poems.txt"
    save_download(page,"导出对读文本",transcript)
    assert "共同底稿\n船。\n词位 3" in transcript.read_text()
    page.reload()
    assert page.locator("#title").inner_text()=="潮痕"
    page.locator("#file").set_input_files(str(ROOT/"examples/码头的末班船.json"))
    page.wait_for_function("document.querySelector('h1').textContent==='码头的末班船'")
    page.locator("#file").set_input_files(str(file))
    page.wait_for_function("document.querySelector('h1').textContent==='潮痕'")
    bad=Path(temp)/"bad.json"
    bad.write_text(json.dumps({**exported,"marks":[[6],[]]}))
    page.locator("#file").set_input_files(str(bad))
    page.wait_for_function("document.querySelector('#message').textContent.includes('越界')")
    assert page.locator("#title").inner_text()=="潮痕" and page.locator("#word-0").get_attribute("aria-pressed")=="true"
    page.locator("#edit").click()
    page.locator("#source").fill("这个词格超过八个字了")
    page.locator("#form .primary").click()
    assert "1–8" in page.locator("#error").inner_text()
    page.locator("#cancel").click()
    # Narrow touch viewport, fresh draft. Validate scroll width and actual touches.
    phone=browser.new_page(viewport={"width":360,"height":812},has_touch=True,is_mobile=True,locale="zh-CN")
    phone.goto(url)
    phone.locator("#vb").tap();phone.locator("#word-26").tap()
    assert phone.locator("#word-26").get_attribute("aria-pressed")=="false"
    assert phone.evaluate("document.documentElement.scrollWidth===innerWidth")
    cell = phone.locator("#word-0")
    size=cell.bounding_box()
    assert size["width"]>90 and size["height"]>=44
    assert phone.locator("#word-0 > span").evaluate("e=>e.getBoundingClientRect().height < 26")
    assert phone.locator(".reading").bounding_box()["y"] < phone.locator("#grid").bounding_box()["y"]
    cell.focus(); cell.press("ArrowDown")
    assert phone.locator("#word-3").evaluate("e=>e===document.activeElement")
    phone.keyboard.press("Tab")
    assert not phone.locator("#grid").evaluate("e=>e.contains(document.activeElement)")
    phone.evaluate("window.scrollTo(0,0)")
    phone.screenshot(path=out/"mobile.png",full_page=True)

    from exchange_flow import check_exchange
    exchanged=check_exchange(browser,url,out,save_download,check_pdf,errors)
    assert not errors, errors
    report={"chromium":browser.version,"desktop":[1280,840],"mobile":[360,812],"page_errors":errors,"exchange":exchanged,"mobile_cell_px":[size["width"],size["height"]],
        "flows":["原创换稿","双角色独立选词","同词异位","键盘方向与空格","撤销重做","本机恢复",
                 "JSON 下载与重开","文本下载","损坏导入保持现稿","超长词提示","窄屏触控"],"print":print_proof}
    (out/"browser.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False))
    browser.close()
