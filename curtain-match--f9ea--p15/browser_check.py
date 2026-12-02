"""Acceptance flow and rendered evidence. Run from this directory. Requires Playwright & Chromium."""
import os
from shutil import which
from pathlib import Path
from tempfile import TemporaryDirectory
import json, mimetypes
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright
HERE=Path(__file__).resolve().parent
E=HERE/'evidence'
with sync_playwright() as api, TemporaryDirectory() as tmp:
    executable = os.environ.get("CHROMIUM") or which("chromium") or which("google-chrome")
    browser = api.chromium.launch(executable_path=executable, args=["--no-sandbox"])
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
    expect(page.locator('#title')).to_have_text(j['name'])
    with page.expect_download() as svg: page.locator('#svg').click()
    path=Path(tmp)/'proof.svg';svg.value.save_as(path)
    page.goto(origin+'proof.svg')
    assert page.locator('svg > defs > pattern').count()==j['panels']
    page.goto(origin);page.select_option('#example','manila')
    page.screenshot(path=E/'quarter.png',full_page=True)
    page.set_viewport_size(dict(width=390,height=844));page.select_option('#example','studio')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=E/'mobile.png',full_page=True)
    page.get_by_role('link',name='Edit measurements').click()
    page.select_option('[name=match]','custom');page.locator('[name=shift]').fill('')
    assert page.locator('#error').is_visible()
    page.select_option('[name=match]','half');assert page.locator('#error').is_hidden()
    page.locator('[name=anchor]').fill('0')
    assert '11,730' in page.locator('#used').inner_text()
    page.set_viewport_size(dict(width=1180,height=860))
    page.locator('#file').set_input_files(HERE/'examples/chalk-error.json')
    expect(page.locator('#audit')).to_be_checked()
    expect(page.locator('#markStatus')).to_contain_text('Chalk marks conflict')
    expect(page.locator('#markIssues li')).to_have_count(2)
    page.locator('.chalk').screenshot(path=E/'chalk-check.png')
    with page.expect_download() as marked:page.locator('#saveMarks').click()
    checked_file=Path(tmp)/'marked.svg';marked.value.save_as(checked_file)
    assert 'chalk mark conflict' in checked_file.read_text()
    with page.expect_download() as marked_job:page.locator('#save').click()
    saved_path=Path(tmp)/'marks.json';marked_job.value.save_as(saved_path)
    page.select_option('#example','wisteria')
    page.locator('#file').set_input_files(saved_path)
    expect(page.locator('#markIssues li')).to_have_count(2)
    page.locator('#resetMarks').click()
    assert 'Marks verified' in page.locator('#markStatus').inner_text()
    page.locator('#marks').fill('incorrect')
    assert page.locator('#save').is_disabled()
    page.locator('#audit').uncheck()
    assert page.locator('#save').is_enabled()
    assert not errors,errors
    browser.close()
print('PASS: real desktop/mobile layouts, invalid recovery, short roll, job re-open, SVG download, print PDF, small-screen edit.')
