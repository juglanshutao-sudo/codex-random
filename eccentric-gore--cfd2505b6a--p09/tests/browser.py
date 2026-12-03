"""Run from the project directory with Chromium, Playwright and PyMuPDF."""
from pathlib import Path
import json, math, os, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
import fitz
root=Path.cwd()
ev=root/'evidence'
server=ThreadingHTTPServer(('127.0.0.1',0),SimpleHTTPRequestHandler)
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1360,'height':900},device_scale_factor=1)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
    page.wait_for_selector('#edgeTable tr',state='attached')
    assert page.locator('#metrics').inner_text().find('200.0–250.0')>=0
    page.locator('#station').focus();page.keyboard.press('ArrowRight')
    assert page.locator('#part').inner_text().startswith('08')
    page.screenshot(path=ev/'desktop.png')
    for control, dest in [('svgBtn','examples/flush.svg'),('csvBtn','examples/flush.csv'),('saveJob','evidence/roundtrip.json')]:
        with page.expect_download() as info:page.locator('#'+control).click()
        info.value.save_as(root/dest)
    page.pdf(path=root/'examples/flush-a4.pdf',prefer_css_page_size=True,print_background=True)
    page.locator('#formBtn').click()
    assert page.locator('#viewTitle').inner_text()=='成形线框'
    page.select_option('#preset','skew')
    page.fill('#angle','88');page.reload();assert page.input_value('#angle')=='88'
    page.fill('#d','601');assert page.locator('#svgBtn').is_disabled()
    page.locator('#file').set_input_files(root/'evidence/roundtrip.json')
    page.wait_for_function("document.getElementById('D').value==='300'")
    page.set_viewport_size({'width':390,'height':844})
    page.locator('#station').focus();page.keyboard.press('ArrowRight')
    page.evaluate('window.scrollTo(0,0)')
    page.screenshot(path=ev/'mobile.png')
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    assert not errors,errors
    browser.close()
pdf=fitz.open(root/'examples/flush-a4.pdf')
assert len(pdf)==8,len(pdf)
page=pdf[0]
assert abs(page.rect.width*25.4/72-210)<.3
assert abs(page.rect.height*25.4/72-297)<.3
pdf[0].get_pixmap(matrix=fitz.Matrix(1,1)).save(ev/'paper-tile.png')
print(json.dumps(dict(pages=len(pdf),page_mm=[round(x*25.4/72,2) for x in [page.rect.width,page.rect.height]], keyboard=True,reload=True,file_roundtrip=True,invalid_blocked=True,mobile_width=390,errors=errors),indent=2))
