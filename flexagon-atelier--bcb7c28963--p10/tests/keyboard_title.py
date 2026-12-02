"""Red/green checks for two V1 reviewer observations, using actual downloads."""
import functools, json, threading, sys
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parent.parent
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory=str(base)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
title='东方传统纸艺工作坊植物纹样试折校验与文化教育公众课程纪念版乙组小组年度作品集第一号样本校验'
assert len(title)==45
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page()
    page.goto(url)
    page.locator('#rotate').focus()
    rotations=[]
    for i in range(3):
        page.keyboard.press('Enter')
        rotations.append([page.evaluate('document.activeElement.id'),page.locator('#rotate').inner_text().strip()])
    page.locator('#project').fill(title)
    with page.expect_download() as dl:
        page.locator('#download').click()
    svg=dl.value.path().read_bytes()
    page.route('**/long-title-proof.svg',lambda route:route.fulfill(content_type='image/svg+xml',body=svg))
    page.goto(url+'long-title-proof.svg')
    text=page.locator('text').filter(has_text=title).first
    box=text.evaluate('e=>{const b=e.getBBox();return [b.x,b.x+b.width,b.y,b.y+b.height]}')
    report={'title_characters':len(title),'svg_title_bounds_mm':box,'rotations':rotations}
    print(json.dumps(report,ensure_ascii=False),flush=True)
    if '--baseline' not in sys.argv:
        assert all(r[0]=='rotate' for r in rotations)
        assert [r[1].split()[-1] for r in rotations]==['120°','240°','0°']
        assert box[0]>=13.9 and box[1]<=283.1 and box[3]<38
        (base/'evidence/long-title.svg').write_bytes(svg)
        page.pdf(path=base/'evidence/long-title.pdf',width='297mm',height='210mm',margin={p:'0' for p in ('left','right','top','bottom')},print_background=True)
    browser.close()
server.shutdown()
