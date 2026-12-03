"""Browser smoke test. Playwright + Chromium. Serve local source bytes in an isolated origin."""
import json
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "http://fold-alley.test/"
MIME = {".html": "text/html", ".js": "application/javascript", ".css": "text/css"}


def serve(route):
    name = urlsplit(route.request.url).path.lstrip("/") or "index.html"
    path = ROOT / name
    if "/" in name or name.startswith(".") or not path.is_file():
        route.abort()
    else:
        route.fulfill(body=path.read_bytes(), content_type=MIME[path.suffix])


with sync_playwright() as api, tempfile.TemporaryDirectory() as tmp:
    browser = api.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    for name, width, height in [("desktop", 1440, 900), ("mobile", 390, 844)]:
        page = browser.new_page(viewport={"width": width, "height": height})
        page.route(ORIGIN + "**", serve)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(ORIGIN)
        page.wait_for_selector("#stage [data-select]")
        assert page.evaluate("document.documentElement.scrollWidth") == width
        page.screenshot(path=ROOT/"evidence"/(name+".png"), full_page=True)
        assert page.locator(".row").count() == 5
        page.locator("#sectionTab").click()
        page.locator("#angle").fill("125")
        assert page.locator("#measurements").get_by_text("-20 mm",exact=True).count()==1
        assert page.locator("#measurements").get_by_text("55.7 mm",exact=True).count()==1
        assert page.locator("#measurements").get_by_text("-55°",exact=True).count()==1
        page.screenshot(path=ROOT/"evidence"/("section-"+name+".png"),full_page=True)
        for button in ["saveSection","saveSweep"]:
            with page.expect_download() as dl:
                page.locator("#"+button).click()
            result=Path(tmp)/dl.value.suggested_filename
            dl.value.save_as(result)
            if button=="saveSection":
                import xml.etree.ElementTree as ET
                root=ET.parse(result).getroot()
                assert root.get("width")=="256mm" and root.find(".//*[@data-point='Ridge']").get("data-y-mm")=="-20.0032"
                report=browser.new_page(viewport={"width":1000,"height":740})
                report.set_content(result.read_text());report.locator("svg").screenshot(path=ROOT/"evidence"/"section-export.png")
                report.close()
            else:
                import csv
                with result.open() as table: rows=list(csv.DictReader(table))
                assert len(rows)==181 and rows[125]["mountain_deg"]=="-55"
        page.locator("#angle").fill("90")
        page.locator("#modelTab").click()
        print(name,"selected side-section, signed measurements and both native exports passed")
        page.locator("#angle").focus()
        page.keyboard.press("ArrowLeft")
        assert page.locator("#degree").text_content() == "89°"
        if name == "mobile":
            assert "H 68 mm" in page.locator("#selectionReadout").inner_text()
            assert page.locator("#selectionReadout").evaluate("el=>parseFloat(getComputedStyle(el).fontSize)") >= 12
            page.set_viewport_size({"width":320,"height":812})
            page.locator("#rename").click()
            page.locator("#newTitle").fill("W"*64)
            page.locator("#confirmName").click()
            assert page.locator("#stage").bounding_box()["y"] < 235
            assert page.evaluate("document.documentElement.scrollWidth")==320
            page.screenshot(path=ROOT/"evidence"/"v2-phone-long-title.png")
            print("320 px / 64 unbroken characters: viewport width 320; bench starts at",page.locator("#stage").bounding_box()["y"])
            page.locator("#rename").click()
            page.locator("#newTitle").fill("花窗巷 · Lantern")
            page.locator("#confirmName").click()
            page.locator("#export").click()
            with page.expect_download() as file:
                page.locator("#pdf").click()
            out=Path(tmp)/"unicode.pdf"
            file.value.save_as(out)
            import fitz
            with fitz.open(out) as pdf:
                assert pdf.metadata["title"]=="花窗巷 · Lantern"
                assert pdf[0].get_images()
                assert "Printed face up." in pdf[0].get_text()
                pdf[0].get_pixmap(matrix=fitz.Matrix(1.3,1.3),colorspace=fitz.csGRAY).save(ROOT/"evidence"/"v2-print-gray.png")
            print("Actual Unicode PDF download: title metadata, embedded title bitmap, assembly instructions; grayscale raster saved")
            page.locator("#sheetTab").click()
            assert page.locator("#stage [data-kind=cut]").count() == 10
            page.close()
            print("390 px: no horizontal overflow, angle keyboard + flat sheet passed")
            continue
        page.locator("#stage [data-select=home] polygon").last.click()
        assert page.locator("input[name=w]").input_value() == "34"
        page.locator("input[name=x]").fill("200")
        page.locator("#apply").click()
        assert "Leave 3 mm" in page.locator("#message").inner_text()
        page.locator("input[name=x]").fill("232")
        page.locator("input[name=h]").fill("50")
        page.locator("#apply").click()
        page.locator("#sheetTab").click()
        assert page.locator('[data-kind="cut"][data-id="home"]').first.get_attribute("points") == "232,55 232,121"
        page.screenshot(path=ROOT/"evidence"/"edited-sheet.png",full_page=True)
        page.locator("#add").click()
        assert page.locator(".row").count() == 6
        page.locator("#remove").click()
        page.locator("#confirmRemove").click()
        assert page.locator(".row").count() == 5
        page.locator("#rename").click()
        page.locator("#newTitle").fill("Archive Lane")
        page.locator("#newTitle").press("Enter")
        saved = Path(tmp)/"archive.json"
        with page.expect_download() as dl:
            page.locator("#save").click()
        dl.value.save_as(saved)
        assert json.loads(saved.read_text())["title"] == "Archive Lane"
        page.reload()
        assert page.locator("#title").inner_text() == "Archive Lane"
        page.locator("#file").set_input_files(ROOT/"examples"/"mercer-lane.fold.json")
        assert page.locator("#title").inner_text() == "Mercer Lane"
        page.locator("#file").set_input_files(saved)
        page.wait_for_function("document.getElementById('title').textContent==='Archive Lane'")
        for fmt in ["svg", "pdf"]:
            page.locator("#export").click()
            with page.expect_download() as dl:
                page.locator("#"+fmt).click()
            out=Path(tmp)/("sheet."+fmt)
            dl.value.save_as(out)
            assert out.stat().st_size > 5000
        page.locator("#file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":b"{}"})
        page.wait_for_function("document.getElementById('message').textContent.startsWith('Could not open')")
        assert page.locator("#title").inner_text() == "Archive Lane"
        assert not errors, errors
        print("1440 px: real model click, overlap, edit, sheet coordinates, add, delete, rename, JSON download + reopen, autosave reload, PDF/SVG downloads, invalid import preserved work")
        page.close()
    browser.close()
