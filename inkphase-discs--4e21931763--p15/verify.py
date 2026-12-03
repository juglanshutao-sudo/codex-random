"""Render and exercise the published local files. Run after node build.cjs."""
import argparse
import json
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import math
import shutil
import subprocess
from pathlib import Path

import fitz
from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence"
PLATES = ROOT / "plates"


def check_geometry(capture):
    # The separate PDF renderer receives the exported SVG, not DOM sampling results.
    catalog = json.loads(subprocess.check_output(
        ["node", "-e", "console.log(JSON.stringify(require('./geometry').editions))"], cwd=ROOT))
    tested = 0
    zooms = []
    for item in catalog:
        svg = PLATES / (item["id"] + ".svg")
        with fitz.open("svg", svg.read_bytes()) as doc:
            page = doc[0]
            assert abs(page.rect.width * 25.4 / 72 - 120) < .02
            pix = page.get_pixmap(matrix=fitz.Matrix(6, 6), alpha=False)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        red, green, blue = image.split()
        assert ImageChops.difference(red, green).getextrema() == (0, 0)
        assert ImageChops.difference(blue, green).getextrema() == (0, 0)
        page_size = 120 / 25.4 * 72 * 6
        if capture:
            angle = math.radians((item["intervals"][5][0][0]-.5)*5)
            center_x = page_size * (.5 + 52/120*math.sin(angle))
            center_y = page_size * (.5 - 52/120*math.cos(angle))
            box = (int(center_x)-80,int(center_y)-70,int(center_x)+80,int(center_y)+70)
            zooms.append(image.crop(box))
        for ring, radius in enumerate((12, 20, 28, 36, 44, 52)):
            for k in range(720):
                angle = (k + .5) / 2
                cell = math.floor((angle+2.5)/5) % 72
                expected = cell >= 36 or any(a <= cell < b for a,b in item["intervals"][ring])
                a = math.radians(angle)
                x = math.floor(page_size/2 + radius/120*page_size*math.sin(a))
                y = math.floor(page_size/2 - radius/120*page_size*math.cos(a))
                assert (red.getpixel((x,y)) < 128) == expected, (item["id"],ring,k)
                tested += 1
    if capture:
        import PIL.ImageDraw
        montage=Image.new("RGB",(480,163),"white")
        labels=PIL.ImageDraw.Draw(montage)
        for i,zoom in enumerate(zooms):
            montage.paste(zoom,(i*160,0))
            labels.text((i*160+5,145),f"PLATE 0{i+1} | R=52 mm",fill="black")
        montage.save(EVIDENCE/"edges.png")
    print(f"SVG: {tested} raster/angular comparisons passed (720 per ring); all pixels neutral; 120 mm.")


def verify_pdf(capture):
    with fitz.open(PLATES / "folio.pdf") as doc:
        assert len(doc) == 3
        renders = []
        for i,page in enumerate(doc):
            assert abs(page.rect.width*25.4/72-297) < .3
            assert abs(page.rect.height*25.4/72-210) < .3
            shapes=page.get_drawings()
            mm=25.4/72
            circle=next(x for x in shapes if x["type"]=="fs" and 119<x["rect"].width*mm<120)
            diameter=(circle["rect"].width+circle["width"])*mm
            ruler=next(x["rect"].width*mm for x in shapes if 49.8<x["rect"].width*mm<50.2 and x["rect"].height*mm<.5)
            assert abs(diameter-120)<.15 and abs(ruler-50)<.15
            print(f"PDF plate {i+1}: cut diameter {diameter:.3f} mm, calibration {ruler:.3f} mm")
            assert "50 mm" in page.get_text() and "120 mm" in page.get_text()
            pix = page.get_pixmap(matrix=fitz.Matrix(1.05,1.05), alpha=False)
            image = Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
            if capture:
                renders.append(image)
                if i == 0:
                    image.save(EVIDENCE / "print.png")
        if capture:
            canvas=Image.new("RGB",(renders[0].width, sum(v.height for v in renders)), "white")
            for i,im in enumerate(renders):
                canvas.paste(im,(0,i*im.height))
            canvas.thumbnail((720,1600))
            canvas.save(EVIDENCE/"sheets.png")
    print("PDF reopened: 3 A4 landscape pages, diameter and ruler labels embedded.")


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main(capture, base):
    check_geometry(capture)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox", "--disable-crashpad-for-testing", "--no-zygote", "--single-process", "--disable-gpu", "--disable-dev-shm-usage"])
        page = browser.new_page(viewport={"width":1320,"height":900},device_scale_factor=1)
        errors=[]
        page.on("pageerror",lambda error: errors.append(str(error)))
        page.goto(base+"/plates/folio.html")
        page.evaluate("document.fonts.ready")
        if capture or not (PLATES/"folio.pdf").exists():
            page.pdf(path=str(PLATES/"folio.pdf"),prefer_css_page_size=True,print_background=True)
        page.goto(base+"/index.html")
        page.evaluate("document.fonts.ready")
        if capture: page.screenshot(path=str(EVIDENCE/"desktop.png"),full_page=True)
        page.get_by_role("button",name="03 / 错拍").click()
        page.locator('[data-r="4"]').click()
        page.locator('[data-dir="1"]').click()
        page.locator("#prev").click()
        assert "71 格" in page.locator("#phase").inner_text()
        page.locator("#next").click()
        assert "00 格" in page.locator("#phase").inner_text()
        page.locator("#scrubber").focus()
        page.keyboard.press("Home")
        for _ in range(7): page.keyboard.press("ArrowRight")
        assert "35° · 黑" in page.locator("#phase").inner_text()
        page.reload()
        assert page.locator('[data-r="4"]').get_attribute("aria-pressed")=="true"
        assert "35° · 黑" in page.locator("#phase").inner_text()
        assert page.locator("#oppositeInk").inner_text()=="黑"
        page.get_by_role("button", name="下一格").click()
        page.get_by_role("button", name="下一格").click()
        page.get_by_role("button", name="下一格").click()
        assert page.locator("#oppositeInk").inner_text()=="白"
        if capture: page.screenshot(path=str(EVIDENCE/"interaction.png"),full_page=True)
        for data in (('opening','开'),('return','回'),('offbeat','错拍')):
            name,title=data
            page.get_by_role("button",name=lambda_text(title)).click()
            with page.expect_download() as d:
                page.locator("#svgLink").click()
            assert d.value.suggested_filename==name+'.svg'
            assert d.value.path().read_bytes()==(PLATES/(name+'.svg')).read_bytes()
        with page.expect_download() as d:
            page.locator(".paper a").click()
        assert d.value.path().read_bytes()==(PLATES/'folio.pdf').read_bytes()
        page.goto(base+"/index.html"+"#e=bad&r=-6&p=999&d=4")
        assert page.locator("#title").inner_text()=="开" and "00 格" in page.locator("#phase").inner_text()
        page.set_viewport_size({"width":390,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        page.get_by_role("button",name="02 / 回").click()
        page.locator('[data-r="5"]').click()
        page.locator("#next").click()
        if capture: page.screenshot(path=str(EVIDENCE/"phone.png"),full_page=True)
        assert not errors,errors
        print("Chromium",browser.version,"desktop + 390px: edition/ring/direction, ±wrap, keyboard, reverse, reload, bad hash, downloads and reopen passed.")
        browser.close()
    verify_pdf(capture)


def lambda_text(title):
    return {"开":"01 / 开","回":"02 / 回","错拍":"03 / 错拍"}[title]


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--capture",action="store_true")
    args = parser.parse_args()
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            main(args.capture,f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
