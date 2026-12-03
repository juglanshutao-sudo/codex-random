"""Drive the running exhibit. Pass base URL and output directory as arguments."""
import argparse
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

p=argparse.ArgumentParser()
p.add_argument('url')
p.add_argument('out',type=Path)
args=p.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as pw, TemporaryDirectory() as temp:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium') or None, args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1320,'height':980},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(args.url)
    page.wait_for_function('document.querySelector("#time").textContent==="3"')
    page.screenshot(path=args.out/'desktop.png')
    page.get_by_role('button',name='下一段').click()
    assert page.locator('#step-count').inner_text() == '2 / 7'
    page.locator('#topology summary').click()
    assert '亏格 2' in page.locator('#proof').inner_text()
    page.select_option('#preset','corner')
    page.wait_for_function('document.querySelector("#time").textContent==="1/2"')
    assert 'NE' in page.locator('#why').inner_text()
    assert page.locator('#next').is_disabled()
    with page.expect_download() as transfer:
        page.locator('#save').click()
    out=Path(temp)/'cert.json'
    transfer.value.save_as(out)
    cert=json.loads(out.read_text())
    assert cert['vertex']=={'sheet':1,'corner':'NE','class':1}
    page.select_option('#preset','short')
    page.wait_for_function('document.querySelector("#time").textContent==="1"')
    page.locator('#upload').set_input_files(out)
    page.wait_for_function('document.querySelector("#time").textContent==="1/2"')
    assert page.locator('#y').input_value()=='1/2'
    page.fill('#h','1 1 3')
    page.locator('.launch').click()
    page.wait_for_function('document.querySelector("#error").textContent.includes("恰好一次")')
    page.select_option('#preset','diagonal')
    page.wait_for_function('document.querySelector("#time").textContent==="3"')
    page.locator('button[data-index="6"]').click()
    assert page.locator('#next').is_disabled()
    page.set_viewport_size({'width':390,'height':844})
    page.locator('#prev').focus()
    page.keyboard.press('Enter')
    assert page.locator('#step-count').inner_text()=='6 / 7'
    page.locator('button[data-index="0"]').click()
    page.evaluate('window.scrollTo({top:0,behavior:"instant"})')
    page.screenshot(path=args.out/'mobile.png',full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
    assert errors==[],errors
    print('PASS Chromium',browser.version,'desktop + mobile, replay, preset, topology, invalid permutation, download + reopen, keyboard')
    browser.close()
