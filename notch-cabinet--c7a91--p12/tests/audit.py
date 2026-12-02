"""Export a plate-wide audit through Chromium and check every minimum independently."""
from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
from playwright.sync_api import sync_playwright
from browser import ROOT,site
sys.path.insert(0,str(ROOT))
from verify_report import verify

def export(page,dest):
    page.locator('#run-audit').click()
    with page.expect_download() as event:
        page.locator('#save-audit').click()
    event.value.save_as(dest)
    return json.loads(dest.read_text())

def main():
    parser=ArgumentParser()
    parser.add_argument('--evidence',type=Path)
    parser.add_argument('--chromium',default='/usr/bin/chromium')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as td,site(ROOT) as url,sync_playwright() as pw:
        out=args.evidence or Path(td)
        out.mkdir(parents=True,exist_ok=True)
        browser=pw.chromium.launch(executable_path=args.chromium,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1360,'height':950})
        page.goto(url)
        page.locator('#file').set_input_files(ROOT/'examples/orbit-proof.notch.json')
        page.wait_for_function("document.querySelector('#plate-title').textContent==='Orbit Proof'")
        r=export(page,out/'v3-orbit.scale-audit.json')
        baseline=verify(r)
        assert baseline['collisions']==[1,1,2,2] and baseline['scale_losses']==[0,0,1,1]
        page.locator('[data-audit-row="2"]').click()
        assert page.locator('#scale').input_value()=='2' and 'identical samples' in page.locator('#witness').inner_text()
        assert 'Broad bars' in page.locator('#witness').inner_text() and 'Checker' in page.locator('#witness').inner_text()
        # Edit one of the formerly colliding motifs, then require a fresh report.
        page.locator('#specimen').select_option('tile-4')
        page.locator('#cells button').first.click()
        assert page.locator('#audit-results').is_hidden()
        edited=export(page,out/'v3-edited.scale-audit.json')
        after=verify(edited)
        assert after['collisions']==[1,1,1,1] and after['scale_losses']==[0,0,0,0]
        page.evaluate("document.querySelector('#status').textContent=''")
        page.locator('.audit').screenshot(path=out/'v3-audit-desktop.png')
        page.evaluate('scrollTo(0,0)')
        page.screenshot(path=out/'v3-desktop.png')
        page.locator('#shift').uncheck()
        assert page.locator('#audit-results').is_hidden()
        page.locator('#rotate').uncheck()
        rigid=verify(export(page,Path(td)/'rigid.json'))
        phone=browser.new_page(viewport={'width':320,'height':800},is_mobile=True,has_touch=True)
        phone.goto(url)
        phone.locator('#sheet [data-tile="tile-3"]').tap()
        phone.locator('#cells button').nth(23).tap()
        phone.locator('#run-audit').tap()
        assert phone.locator('#audit-results').is_visible()
        phone.locator('.audit').screenshot(path=out/'v3-audit-mobile.png')
        phone.evaluate('scrollTo(0,0)')
        phone.screenshot(path=out/'v3-mobile.png')
        assert phone.evaluate('document.documentElement.scrollWidth===320')
        # Reject altered input that still has a valid JSON shape.
        bad=deepcopy(r)
        bad['pairs'][0]['samples'][0]['units']=1
        try:
            verify(bad)
        except ValueError as err:
            tamper=str(err)
        else:
            raise AssertionError('Modified numerical report passed verification')
        print(json.dumps({'chromium':browser.version,'before_edit':baseline,'after_edit':after,'transforms_off':rigid,'tampered_report':tamper},indent=2))
        browser.close()

if __name__=='__main__':
    main()
