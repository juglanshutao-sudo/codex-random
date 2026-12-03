"""Replay normal workflow in Chromium and regenerate visual evidence if --save DIR is given."""
import argparse
import functools
import http.server
import json
from pathlib import Path
import tempfile
import threading
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
def run(args):
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    results=[]
    out=args.save
    if out: out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
        for name,w,h in [('desktop',1280,900),('mobile',390,844)]:
            page=browser.new_page(viewport={'width':w,'height':h},accept_downloads=True)
            faults=[];page.on('pageerror',lambda error:faults.append(str(error)))
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            page.locator('#chart g').first.wait_for()
            if out: page.screenshot(path=str(out/f'{name}.png'))
            page.select_option('#preset','1');page.fill('#name','海湾实验');page.fill('#width','24');page.fill('#height','19')
            page.locator('#controls button').click();page.locator('#symbol').click()
            page.locator('#chart g').nth(16).locator('text').click()
            selected=page.locator('#readout').inner_text();assert '第 17 针' in selected
            page.click('#mark');page.click('#unfinished')
            assert page.locator('#needle').input_value()=='18'
            page.click('#mark');page.click('#mark');page.click('#mark')
            assert page.locator('#progress-count').inner_text()=='已绣 2 / 112 针'
            if out:
                page.locator('.plate').scroll_into_view_if_needed()
                page.screenshot(path=str(out/f'{name}-progress.png'))
            paths={}
            for k in ['csv','svg','json']:
                with page.expect_download() as event:page.click('#'+k)
                paths[k]=Path(tmp)/f'{name}.{k}';event.value.save_as(paths[k])
            doc=json.loads(paths['json'].read_text());assert doc['pattern']['name']=='海湾实验'
            rows=paths['csv'].read_text().strip().splitlines()[1:];count=len(rows)
            assert len(ET.parse(paths['svg']).findall('.//{*}g'))==count
            assert sum(int(row.split(',')[6]) for row in rows)==24*19
            page.select_option('#preset','2');page.set_input_files('#file',paths['json'])
            page.wait_for_function("document.querySelector('#title').textContent==='海湾实验'")
            assert page.locator('#needle').input_value()=='18' and page.locator('#mark').get_attribute('aria-pressed')=='true'
            assert page.locator('#progress-count').inner_text()=='已绣 2 / 112 针'
            wrong=json.loads(paths['json'].read_text());wrong['progress']['runs']=[[17,18],[18,19]]
            page.set_input_files('#file',{'name':'overlap.json','mimeType':'application/json','buffer':json.dumps(wrong).encode()})
            page.wait_for_function("document.querySelector('#message').textContent.includes('重叠')")
            assert page.locator('#progress-count').inner_text()=='已绣 2 / 112 针'
            page.fill('#name','改名保留');page.locator('#controls button').click()
            assert page.locator('#progress-count').inner_text()=='已绣 2 / 112 针'
            before=page.locator('#shape').inner_text()
            page.set_input_files('#file',{'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
            page.wait_for_function("document.querySelector('#message').textContent.includes('打开失败')")
            assert page.locator('#shape').inner_text()==before;assert not faults
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            results.append(dict(viewport=name,selected=selected,downloaded_stitches=count,reopened=doc['pattern']['name'],invalid_kept=True,saved_marks=2,restored_cursor=18,overlap_rejected=True))
            # Inspect rendered printable text extents on an extreme legal four-column sheet.
            tiny={"format":"flame-stitch/1","pattern":dict(doc["pattern"],width=4,height=4,name="针"*50,
                  colors=["#888888"]*12)}
            page.set_input_files('#file',{'name':'narrow.json','mimeType':'application/json','buffer':json.dumps(tiny).encode()})
            page.wait_for_function("document.querySelector('#title').textContent.length===50")
            page.click('#zoom');assert page.locator('#chart').evaluate('el=>el.scrollWidth>el.clientWidth')
            page.click('#zoom')
            with page.expect_download() as event: page.click('#svg')
            narrow=Path(tmp)/f'narrow-{name}.svg';event.value.save_as(narrow)
            proof=browser.new_page()
            proof.set_content(narrow.read_text())
            fits=proof.locator('svg').evaluate("""svg=>{const b=svg.viewBox.baseVal;return [...svg.querySelectorAll('text')].every(t=>{
              const r=t.getBBox();return r.x>=0&&r.y>=0&&r.x+r.width<=b.width&&r.y+r.height<=b.height})}""")
            assert fits;proof.close()
            results[-1]['four_columns_12_colors_50char_title_in_bounds']=fits
            page.close()
        browser.close()
    server.shutdown()
    print(json.dumps(results,ensure_ascii=False,indent=2))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--save',type=Path);run(ap.parse_args())
