"""Reproduce referee geometry and V3 editing with Chromium and local static resources."""
from pathlib import Path
import json
import os
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
url='http://cutboard.test/'
def route(r):
    rel=unquote(urlsplit(r.request.url).path.lstrip('/')) or 'index.html'
    file=root/rel
    if file.is_file():
        r.fulfill(path=file,content_type='text/javascript' if file.suffix=='.mjs' else None)
    else:
        r.fulfill(status=404,body='Not found')
def near_case(p):
    p.goto(url)
    p.locator('.shot').first.wait_for()
    scene=p.evaluate("""async()=>{const m=await import('./model.mjs');let d=m.sample();
        d.shots[0]={...d.shots[0],a:{x:40,y:30},b:{x:60,y:30},c:{x:50,y:31},aim:'both',lens:32};
        return d;}""")
    p.locator('#file').set_input_files({'name':'near.axis.json','mimeType':'application/json','buffer':json.dumps(scene).encode()})
    p.wait_for_function("document.querySelector('#cutTitle').textContent==='轴上机位'")
    assert '重合' not in p.locator('#detail').inner_text()
    assert 'A、B 头部中心在画外' in p.locator('#order').inner_text()
    assert '右手为＋侧' in p.locator('.axis-key').inner_text()
    with p.expect_download() as d:
        p.locator('#export').click()
    html=Path(d.value.path()).read_text()
    assert 'A、B 头部中心在画外' in html
    p.screenshot(path=root/'evidence/v2-mobile-near.png',full_page=True)
    print('V2 Chromium near-axis fixture:', p.locator('#detail').inner_text(),p.locator('#order').inner_text(),'; HTML includes the same evidence; mobile directed axis key present.')
def main():
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
        print('Chromium',b.version)
        ctx=b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,accept_downloads=True)
        ctx.route(url+'**',route)
        near_case(ctx.new_page())
        b.close()
if __name__=='__main__':
    main()
