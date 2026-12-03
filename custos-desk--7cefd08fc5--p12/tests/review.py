"""Reproduce two editorial failures through the real controls and standalone SVG."""
import argparse
import json
import mimetypes
import shutil
from pathlib import Path
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--observe',action='store_true')
args=parser.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
    page = browser.new_page()
    def local(route):
        rel=unquote(urlsplit(route.request.url).path).lstrip('/') or 'index.html'
        path=root/rel
        if path.is_file():
            route.fulfill(path=path,content_type=mimetypes.guess_type(rel)[0] or 'application/octet-stream')
        else: route.abort()
    page.route('http://custos.test/**',local)
    page.goto('http://custos.test/')
    page.wait_for_selector('[data-cell="0"]')
    page.locator('#width').select_option('300')
    page.locator('#scoreTitle').fill('W'*60)
    page.locator('#scoreTitle').press('Tab')
    with page.expect_download() as dl: page.locator('#svg').click()
    target=args.out/'long-title.svg'
    dl.value.save_as(target)
    student=browser.new_page()
    student.route('http://score.test/result.svg',lambda r:r.fulfill(path=target,content_type='image/svg+xml'))
    student.goto('http://score.test/result.svg')
    title=student.evaluate("""() => {
      const svg=document.documentElement, title=svg.querySelector('text');
      const spans=title.querySelectorAll('tspan');
      const lines=spans.length ? Array.from(spans) : [title];
      return {right:Math.max(...lines.map(l=>{const b=l.getBBox();return b.x+b.width})),
              width:svg.viewBox.baseVal.width, lines:lines.length, text:lines.map(l=>l.textContent).join('')};
    }""")
    page.locator('#notes').fill('H4')
    page.locator('#width').select_option('440')
    draft={'value':page.locator('#notes').input_value(),'width':page.locator('#width').input_value(),
           'focus':page.evaluate('document.activeElement.id'),
           'score':page.locator('[data-cell="0"]').get_attribute('aria-label')}
    page.locator('#notes').fill('D4-E4')
    page.locator('.apply').click()
    draft['corrected']=page.locator('[data-cell="0"]').get_attribute('aria-label')
    print(json.dumps({'title':title,'draft':draft},indent=2))
    if not args.observe:
        assert title['right'] <= title['width'] and title['text']=='W'*60
        assert draft=={'value':'H4','width':'300','focus':'notes','score':'Lu- · C4 to D4','corrected':'Lu- · D4 to E4'},draft
    browser.close()
