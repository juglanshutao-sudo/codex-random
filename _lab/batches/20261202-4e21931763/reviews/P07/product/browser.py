"""Usage: python browser.py <frozen P07>. Requires Chromium, Playwright and Poppler."""
import subprocess
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
p=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as temp,sync_playwright() as pw:
    b=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-crashpad-for-testing"])
    page=b.new_page(viewport={"width":390,"height":844},accept_downloads=True)
    # Embed the frozen stylesheet and scripts to replay the page on an offline browser.
    html=(p/"demo.html").read_text()
    html=html.replace('<link rel="stylesheet" href="style.css">',"<style>"+(p/"style.css").read_text()+"</style>")
    for asset in ["fit.js","sample.js","app.js"]:
        html=html.replace(f'<script src="{asset}"></script>',"<script>"+(p/asset).read_text()+"</script>")
    page.set_content(html)
    page.set_default_timeout(6000)
    target=page.locator("#diagnostics")
    target.scroll_into_view_if_needed()
    assert "0.99783" in target.inner_text() and "-3.10%" in target.inner_text()
    assert target.bounding_box()["y"]<844 and page.evaluate("document.documentElement.scrollWidth")==390
    print("Mobile diagnostics visible after scrolling:",target.inner_text())
    page.locator("#reference").fill("75")
    page.locator("#reference").press("Tab")
    assert "外推" in page.locator("#state").inner_text()
    page.locator("#edit").click()
    page.locator("[name=volumeM3]").fill("550")
    page.locator("#cancel").click()
    assert "453.9" in page.locator("#basis").inner_text()
    t=Path(temp)
    for key,name in (("save","field.json"),("exportCsv","field.csv")):
        with page.expect_download() as dl: page.locator("#"+key).click()
        dl.value.save_as(t/name)
    assert len((t/"field.csv").read_text().splitlines())==13
    qref=page.locator("#q").inner_text()
    page.close()
    page=b.new_page(viewport={"width":390,"height":844},accept_downloads=True)
    page.set_content(html)
    page.set_default_timeout(6000)
    page.locator("#open").set_input_files(t/"field.json")
    page.wait_for_function("document.getElementById('reference').value==='75'")
    assert page.locator("#q").inner_text()==qref
    print("75 Pa extrapolation, cancelled edit, JSON/CSV download and same displayed Q on reopen:",qref)
    page.set_viewport_size({"width":1100,"height":850})
    page.emulate_media(media="print")
    page.pdf(path=t/"field.pdf",format="A4")
    pages=subprocess.check_output(["pdftotext","-layout",t/"field.pdf","-"],text=True)
    assert "Sisimiut" in pages and "440.10" in pages and "Q75" in pages
    print("PDF contains selected reference, building and final point. Pages",len([x for x in pages.split("\f") if x.strip()]))
    b.close()
