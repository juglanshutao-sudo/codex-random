"""Render frozen standalone revision HTML; verify narrow screen and actual PDF."""
import subprocess,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
p=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pl:
    b=pl.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--no-zygote","--single-process","--disable-gpu","--disable-dev-shm-usage","--disable-crashpad-for-testing","--disable-background-networking"])
    page=b.new_page(viewport={"width":390,"height":844})
    page.set_content((p/"demo/revision/index.html").read_text())
    panel=page.locator("details.issue")
    panel.locator("summary").click()
    assert "A25" in panel.inner_text() and "A26" in panel.inner_text() and page.evaluate("document.documentElement.scrollWidth")==390
    assert panel.get_by_text("下载签位变更 CSV").get_attribute("href")=="lot-changes.csv"
    assert "叶舟" in page.locator("#h1 tbody tr").nth(1).inner_text()
    page.emulate_media(media="print")
    pdf=Path(tmp)/"r4.pdf";page.pdf(path=pdf,prefer_css_page_size=True)
    pages=[s for s in subprocess.check_output(["pdftotext","-layout",pdf,"-"],text=True).split("\f") if s.strip()]
    assert len(pages)==5
    for i,s in enumerate(pages,1):
        z="".join(s.split())
        assert "R04/50ecdb9a0b" in z and f"第{i:02d}组" in z
    print("390px revision disclosure: old/new tie places, both athlete IDs, CSV target and lane 2 occupant verified. Five printed R04 heats all have their own heat and revision fingerprint.")
    b.close()
