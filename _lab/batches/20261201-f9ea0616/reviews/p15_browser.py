"""Independent worktable flow from an editable job through printed ticket and SVG."""
import json
import mimetypes
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from playwright.sync_api import expect, sync_playwright

# None selects the browser installed by Playwright.
chromium = os.environ.get("CHROMIUM") or shutil.which("chromium") or shutil.which("google-chrome")

root=Path(__file__).resolve().parents[4]/'curtain-match--f9ea--p15'
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
    b=p.chromium.launch(executable_path=chromium,args=["--no-sandbox"])
    pg=b.new_page(viewport=dict(width=390,height=844))
    def serve(route):
        f=root/(Path(urlsplit(route.request.url).path).name or 'index.html')
        if f.is_file(): route.fulfill(path=f,content_type=mimetypes.guess_type(f)[0])
        else: route.fulfill(status=404)
    pg.route('http://localhost:4173/**',serve)
    pg.goto('http://localhost:4173/')
    pg.get_by_text('Edit measurements', exact=True).click()
    assert pg.evaluate('scrollY')>300
    pg.select_option('[name=match]','custom'); pg.locator('[name=shift]').fill('')
    pg.select_option('[name=match]','half')
    assert pg.locator('#shiftLabel').is_hidden() and pg.locator('#error').is_hidden()
    pg.get_by_text('View ticket',exact=True).click()
    pg.locator("[name=roll]").fill("11599.99")
    assert '0.01' in pg.locator('#fitmsg').inner_text()
    pg.locator("[name=roll]").fill("11600")
    with pg.expect_download() as dl: pg.locator('#save').click()
    f=Path(tmp)/'job.json';dl.value.save_as(f)
    pg.select_option('#example','manila')
    pg.locator('#file').set_input_files(f)
    expect(pg.locator('[name=roll]')).to_have_value('11600')
    expect(pg.get_by_text('Fits this roll',exact=True)).to_be_visible()
    with pg.expect_download() as dl: pg.locator('#svg').click()
    svg=Path(tmp)/'job.svg';dl.value.save_as(svg);assert ET.parse(svg).getroot().tag.endswith('svg')
    pdf=Path(tmp)/'ticket.pdf';pg.pdf(path=pdf,print_background=True,prefer_css_page_size=True)
    text=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True)
    assert 'Bottom fold' in text and '11,450' in text and '150 / 150' in text
    print('PASS mobile jump, hidden-field recovery, 0.01 mm short, exact-fit saved/reopened, parse SVG and extracted print ticket incl 11,450 mm lower fold')
    b.close()
