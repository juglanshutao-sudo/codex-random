"""Acceptance flow and rendered evidence. Run from this directory. Requires Playwright & Chromium."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, mimetypes
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent
E=HERE/'evidence'
with sync_playwright() as api, TemporaryDirectory() as tmp:
    browser=api.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport=dict(width=1280,height=940))
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    origin='http://localhost:4173/'
    def serve(route):
        name=Path(urlsplit(route.request.url).path).name or 'index.html'
        file=(Path(tmp) if name=='proof.svg' else HERE)/name
        route.fulfill(path=file,content_type=mimetypes.guess_type(name)[0]) if file.is_file() else route.fulfill(status=404)
    page.route(origin+'**',serve)
    page.goto(origin)
    assert '11,600' in page.locator('#used').inner_text()
    page.screenshot(path=E/'desktop.png',full_page=True)
    page.pdf(path=E/'studio-ticket.pdf',print_background=True,prefer_css_page_size=True)
    page.locator('[name=roll]').fill('11599.99')
    assert '0.01' in page.locator('#fitmsg').inner_text()
    page.locator('[name=repeat]').fill('0')
    assert page.locator('#error').is_visible() and page.locator('#print').is_disabled()
    page.select_option('#example','manila')
    assert page.locator('#error').is_hidden()
    with page.expect_download() as saved: page.locator('#save').click()
    path=Path(tmp)/'job.json';saved.value.save_as(path)
    j=json.loads(path.read_text())
    assert j==json.loads((HERE/'examples/manila.json').read_text())
    page.select_option('#example','studio')
    page.locator('#file').set_input_files(path)
    assert page.locator('#title').inner_text()==j['name']
    with page.expect_download() as svg: page.locator('#svg').click()
    path=Path(tmp)/'proof.svg';svg.value.save_as(path)
    page.goto(origin+'proof.svg')
    assert page.locator('svg > defs > pattern').count()==j['panels']
    page.goto(origin);page.select_option('#example','manila')
    page.screenshot(path=E/'quarter.png',full_page=True)
    page.set_viewport_size(dict(width=390,height=844));page.select_option('#example','studio')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=E/'mobile.png',full_page=True)
    page.locator('[name=anchor]').fill('0')
    assert '11,730' in page.locator('#used').inner_text()
    assert not errors,errors
    browser.close()
print('PASS: real desktop/mobile layouts, invalid recovery, short roll, job re-open, SVG download, print PDF, small-screen edit.')
