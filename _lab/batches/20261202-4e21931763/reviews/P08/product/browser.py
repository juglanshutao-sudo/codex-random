"""Usage: python browser.py <frozen P08>. Requires Chromium, Playwright and Poppler."""
import subprocess
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
p=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as temp,sync_playwright() as pw:
    b=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-crashpad-for-testing"])
    t=Path(temp)
    page=b.new_page(viewport={"width":390,"height":844},accept_downloads=True)
    subprocess.run([sys.executable,"-B",p/"lane_draw.py","export",p/"data/club-r01.json",t/"issued"],check=True,capture_output=True)
    page.set_content((t/"issued/index.html").read_text())
    page.set_default_timeout(6000)
    assert page.evaluate("document.documentElement.scrollWidth")==390
    page.get_by_role("link",name="第5组").click()
    page.wait_for_selector('a[href="#h5"][aria-current="location"]',state="attached")
    page.wait_for_function("""() => { const r = document.querySelector('#h5').getBoundingClientRect(); return r.y < innerHeight && r.bottom > 0 }""")
    print("Mobile 390px: heat 5 navigation reached actual final heat.")
    link=page.get_by_text("下载分配追踪 CSV")
    assert link.get_attribute("href")=="trace.csv" and link.get_attribute("download") is not None
    assert (t/"issued/trace.csv").read_bytes()==(p/"demo/trace.csv").read_bytes()
    page.evaluate("window.print=()=>{window.pressed=true}")
    page.get_by_text("打印出发单").click()
    assert page.evaluate("window.pressed")
    page.emulate_media(media="print")
    page.pdf(path=t/"sheets.pdf",prefer_css_page_size=True)
    text=subprocess.check_output(["pdftotext","-layout",t/"sheets.pdf","-"],text=True)
    pages=[x for x in text.split("\f") if x.strip()]
    assert len(pages)==5
    for i,s in enumerate(pages,1):
        compressed="".join(s.split())
        assert f"第{i:02d}组" in compressed and "R01/5728a616e7" in compressed
    assert "江月" in pages[0] and "陈雨桐" in pages[-1]
    print("Five PDF pages each contain the proper heat, revision and matching fingerprint. First and last athletes verified. Download link targets matching frozen trace.")
    b.close()
