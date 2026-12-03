"""Render frozen HTML with its local assets embedded, using Chromium and Playwright."""
from pathlib import Path
import json, re, sys, tempfile
from playwright.sync_api import sync_playwright
p=Path(sys.argv[1]).resolve()
html=(p/"demo.html").read_text()
html=re.sub(r'<link rel="stylesheet" href="([^"]+)">',lambda m:"<style>"+(p/m[1]).read_text()+"</style>",html)
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:"<script>"+(p/m[1]).read_text()+"</script>",html)
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pl:
    b=pl.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--no-zygote","--single-process","--disable-gpu","--disable-dev-shm-usage","--disable-crashpad-for-testing","--disable-background-networking"])
    page=b.new_page(viewport={"width":390,"height":844},accept_downloads=True)
    page.set_content(html)
    assert page.evaluate("document.documentElement.scrollWidth")==390
    assert page.locator("#diagnostics").bounding_box()["y"]<800
    print(page.locator("#diagnostics").inner_text())
    page.locator("#minNet").fill("52")
    page.get_by_role("button",name="计算情景").click()
    assert "408.96" in page.locator("#studyResult").inner_text()
    with page.expect_download() as dl: page.locator("#saveStudy").click()
    out=Path(tmp)/"study.json";dl.value.save_as(out)
    assert json.loads(out.read_text())["analysis"]["pointIds"]==[11,12]
    page.locator("#minNet").fill("100")
    page.get_by_role("button",name="计算情景").click()
    assert page.locator("#saveStudy").is_disabled()
    page.locator("#minNet").fill("0")
    page.get_by_role("button",name="计算情景").click()
    assert page.locator("#saveStudy").is_enabled()
    print("390px first-screen R²; two-point cut, downloaded JSON, invalid-cut disable and recovery passed.")
    b.close()
