"""From a frozen project root: python /path/to/replay.py FRESH_OUTPUT_DIR"""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from xml.etree import ElementTree as ET
import subprocess,sys
from playwright.sync_api import sync_playwright

root=Path.cwd();out=Path(sys.argv[1]).resolve();out.mkdir()
fixture='title 双接试片\nnote 留出线尾。\nfinish 藏线。\nR A 0 0 -54 -55 20 : 3 -hub 2\nRW\nR B 0 0 48 -60 23 : 2 +A.hub 1 +A.hub 3\n'
(out/'two.picot').write_text(fixture)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=b.new_page(viewport=dict(width=390,height=844),has_touch=True)
    page.goto(url)
    page.locator('#step').select_option('21')
    print('six-petal closure',page.locator('#detail').inner_text())
    page.locator('#library').select_option('clover')
    page.locator('#step').select_option('3')
    print('clover second use',page.locator('#detail').inner_text())
    page.locator('#upload').set_input_files(out/'two.picot')
    page.wait_for_function("document.querySelector('#title').textContent==='双接试片'")
    page.locator('#next').click()
    print('RW',page.locator('#detail').inner_text())
    page.locator('#next').click()
    print('count',page.locator('#metrics').inner_text(),'witness',page.locator('#detail').inner_text())
    assert '第2次接入' in page.locator('#detail').inner_text()
    with page.expect_download() as d:page.locator('#svg').click()
    d.value.save_as(out/'two.svg')
    result=subprocess.run(['node','export.cjs',out/'two.picot',out/'cli.svg'],text=True,capture_output=True,check=True)
    print(result.stdout, 'CLI and UI SVG byte-equal', (out/'two.svg').read_bytes()==(out/'cli.svg').read_bytes())
    svg=ET.parse(out/'two.svg').getroot()
    print('SVG join IDs',[e.attrib['data-join'] for e in svg.iter() if 'data-join' in e.attrib])
    assert '第2次接入' in ''.join(svg.itertext())
    proof=b.new_page(viewport=dict(width=760,height=790))
    proof.set_content((out/'two.svg').read_text());proof.screenshot(path=out/'double-join.png')
    page.locator('#edit').click()
    bad=fixture.replace('3 -hub 2','3 +B.tip 2').replace('2 +A.hub 1 +A.hub 3','2 -tip 1 +A.hub 3')
    page.locator('#source').fill(bad);page.locator('#check').click()
    print('bad',page.locator('#warnings').inner_text(),'SVG disabled',page.locator('#svg').is_disabled())
    assert page.locator('#svg').is_disabled()
    changed=fixture.replace('title 双接试片','title 双接试片校样').replace('3 -hub 2','3 -hub 4')
    page.locator('#source').fill(changed);page.locator('#check').click()
    with page.expect_download() as d:page.locator('#save').click()
    d.value.save_as(out/'reopen.picot')
    page.locator('#upload').set_input_files(out/'reopen.picot')
    page.wait_for_function("document.querySelector('#title').textContent==='双接试片校样'")
    assert (out/'reopen.picot').read_text()==changed
    page.locator('#step').select_option('3')
    print('reopened',page.locator('#metrics').inner_text(),'contains second use', '第2次接入' in page.locator('#detail').inner_text())
    # Make a further change that exists solely in the browser draft.
    pending=changed.replace('双接试片校样','手中的新稿')
    page.locator('#source').fill(pending);page.locator('#check').click()
    page.locator('#library').select_option('reed')
    page.locator('#library').focus();page.keyboard.press('End');page.keyboard.press('ArrowDown')
    print('after last accessible library item',page.locator('#library').input_value(),'custom hidden',page.locator('#library option[value=custom]').evaluate('node=>node.hidden'))
    print('visible named choices',page.locator('#library option:not([hidden])').all_text_contents())
    page.reload()
    print('reload after changing library title',page.locator('#title').inner_text(),'custom draft still stored',page.evaluate("JSON.parse(localStorage.getItem('picot-ledger-v1-workspace')).drafts.custom.includes('手中的新稿')"))
    page.locator('#upload').set_input_files(out/'reopen.picot')
    page.wait_for_function("document.querySelector('#title').textContent==='双接试片校样'")
    print('reopen saved file after switching, pending draft still stored',page.evaluate("JSON.parse(localStorage.getItem('picot-ledger-v1-workspace')).drafts.custom.includes('手中的新稿')"))
    b.close()
server.shutdown()
