"""Reviewer's two exact counterexamples through the visible controls on a touch viewport."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from xml.etree import ElementTree as ET

from playwright.sync_api import sync_playwright

parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--baseline',action='store_true')
args=parser.parse_args()
out=args.out
out.mkdir(exist_ok=True,parents=True)
root=Path(__file__).resolve().parents[1]
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
results={}
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,accept_downloads=True)
    page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
    for name,lines in [('double',[(10,30),(30,10),(70,90),(90,70)]),('dense',[(6*i,100-6*i) for i in range(16)])]:
        page.locator('#edit').tap()
        page.locator('#endpoints').fill('\n'.join(f'{a},{b}' for a,b in lines))
        page.get_by_text('应用线束').tap()
        page.locator('#title').fill('双交会' if name=='double' else '十六线共点')
        page.locator('#scan').focus()
        page.keyboard.press('Home')
        page.locator('#next').tap()
        assert page.locator('#scanvalue').inner_text()=='50.0%'
        info={'order':page.locator('#order').inner_text(),'order_height_px':page.locator('#order').bounding_box()['height']}
        if not args.baseline:
            tags=page.locator('#sheet [data-role="cross-label"]')
            info['paper_labels']=tags.all_text_contents()
            info['paper_label_px']=tags.first.bounding_box()['height']
            info['readout']=page.locator('#crossings').inner_text()
            assert info['paper_label_px']>=12
            assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
            if name=='double':
                assert info['paper_labels']==['1 A×B','2 C×D']
                assert tags.nth(0).bounding_box()['y']<tags.nth(1).bounding_box()['y']
                assert 'A B → B A' in info['readout'] and 'C D → D C' in info['readout']
            else:
                assert info['paper_labels']==['1 · 16线']
                assert '120 对' in info['readout'] and 'A×B' not in info['readout']
                assert page.locator('#crossings').bounding_box()['height']<138
                page.locator('#crossings summary').tap()
                detail=page.locator('#crossings .pair-list').inner_text()
                assert len(detail.split('、'))==120 and 'A×P' in detail and 'O×P' in detail
                page.locator('#crossings summary').tap()
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path=out/(name+'-mobile.png'))
            page.locator('#pull').tap()
            if name=='double':
                with page.expect_download() as result:page.locator('#save').tap()
                result.value.save_as(str(out/'double-studio.json'))
                page.locator('#reroll').tap()
                page.locator('#file').set_input_files(str(out/'double-studio.json'))
                page.wait_for_function("document.querySelector('#status').textContent.includes('已打开')")
                assert tags.all_text_contents()==info['paper_labels']
            card=page.locator('.proof').last
            for plate in (['-1','1'] if name=='double' else ['-1']):
                card.locator('select').select_option(plate)
                with page.expect_download() as result:card.get_by_text('导出 SVG').tap()
                file=out/(name+'-'+('composite' if plate=='-1' else 'plate2')+'.svg')
                result.value.save_as(str(file))
                xml=ET.parse(file).getroot()
                assert 'cross-label' not in file.read_text() and 'data-live-guide' not in file.read_text()
                assert not any('×' in ''.join(el.itertext()) for el in xml.iter())
                if plate=='1':
                    assert [g.get('id') for g in xml if g.get('{http://www.inkscape.org/namespaces/inkscape}groupmode')]==['print-ink-2']
        results[name]=info
    results['browser']=browser.version
    browser.close()
print(json.dumps(results,indent=2,ensure_ascii=False))
