"""Capture the same independent review example in an explicitly supplied revision."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument('root', type=Path)
parser.add_argument('out', type=Path)
parser.add_argument('--baseline', action='store_true')
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=args.root))
Thread(target=server.serve_forever, daemon=True).start()
code = 'TC1/AC-EF-BC-DF-AD-CE-BD-AE-AB'
observations = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for width,height in [(1280,720),(390,770)]:
        page = browser.new_page(viewport={'width':width,'height':height},has_touch=width==390,is_mobile=width==390)
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        page.locator('#exchange').click();page.locator('#share').fill(code);page.locator('#read').click();page.locator('#live').click()
        page.evaluate('scrollTo(0,0)');target=page.locator('#prev' if args.baseline else '#preloss')
        result={'size':[width,height],'code':code,'fromTerminal':page.locator('#turnname').inner_text(),'previousControlTop':target.bounding_box()['y'],'viewportHeight':height,'certificate':page.locator('#certificate').inner_text()}
        if args.baseline:
            assert result['previousControlTop']>=height
            assert not page.locator('#certificate button').count()
            target.click();page.locator('#moves button').nth(4).click()
        else:
            assert result['previousControlTop']+target.bounding_box()['height']<=height
            page.screenshot(path=args.out/f'certificate-{width}.png')
            target.click();assert page.locator('#occupied').inner_text()=='8' and page.locator('#lampA').is_disabled();page.locator('#chartLive').click()
            b=page.locator('#certificate button[data-ply="5"]').first
            b.tap() if width==390 else (b.focus(),page.keyboard.press('Enter'))
            assert page.locator('#chartLive').evaluate('e=>e===document.activeElement')
            assert page.locator('#selection').inner_text()=='第 5 手 · 朱方 AD'
            assert page.locator('#wires line.inspected').count()==1
            result['selectedDirectlyFromCertificate']=page.locator('#selection').inner_text()
            page.locator('#chartNext').click();assert page.locator('#occupied').inner_text()=='6'
            page.locator('#chartPrev').click();assert page.locator('#occupied').inner_text()=='5'
        result['arrivedPly']=page.locator('#occupied').inner_text();assert result['arrivedPly']=='5'
        page.evaluate('scrollTo(0,0)');page.screenshot(path=args.out/f'jump-{width}.png');observations.append(result)
        page.close()
    browser.close()
server.shutdown()
print(json.dumps(observations,ensure_ascii=False,indent=2))
