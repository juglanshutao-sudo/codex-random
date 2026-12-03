"""Reproduce screenshots and file round trips. Accept a project-owned output path."""
import os
import sys
import json
import tempfile
from threading import Thread
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
scratch = Path('/tmp/picot-ledger--5fb1bc7f--p16')
scratch.mkdir(exist_ok=True)
os.environ['TMPDIR'] = str(scratch)
tempfile.tempdir = str(scratch)
dest = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()).resolve()
dest.mkdir(parents=True,exist_ok=True)
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(root),**kwargs)
    def translate_path(self,path):
        if path=='/print-proof.svg':return str(dest/'tideflower.svg')
        return super().translate_path(path)
    def log_message(self,*args):
        pass
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv('CHROME_BIN','/usr/bin/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
    page = browser.new_page(viewport={'width':1366,'height':900},device_scale_factor=1)
    faults = []
    page.on('pageerror',lambda e:faults.append(str(e)))
    page.goto(url+'/index.html')
    page.locator('#chart svg').wait_for()
    assert page.locator('#metrics').inner_text().find('156') >= 0
    page.screenshot(path=dest/'desktop.png')
    page.locator('#step').select_option('21')
    assert 'A0.left' in page.locator('#detail').inner_text()
    page.screenshot(path=dest/'closure.png')
    page.locator('#next').click()
    assert '翻面' in page.locator('#detail').inner_text()
    page.locator('#back').click()
    page.locator('#chart [data-step="1"].pick').click()
    assert page.locator('#step').input_value()=='1'
    with page.expect_download() as pending:
        page.locator('#svg').click()
    pending.value.save_as(dest/'tideflower.svg')
    tree=ET.parse(dest/'tideflower.svg')
    assert sum('data-join' in node.attrib for node in tree.iter())==6
    assert 'A0.left' in ''.join(tree.getroot().itertext())
    page.locator('#library').select_option('reed')
    assert '92' in page.locator('#metrics').inner_text()
    page.locator('#edit').click()
    score=page.locator('#source').input_value()
    edited=score.replace('title 芦梢短边','title 芦梢试织').replace('repeat 4 shift','repeat 3 shift')
    page.locator('#source').fill(edited)
    page.locator('#check').click()
    assert '72' in page.locator('#metrics').inner_text()
    with page.expect_download() as pending:
        page.locator('#save').click()
    fname=dest/'reed-edited.picot'
    pending.value.save_as(fname)
    assert fname.read_text()==edited
    page.reload()
    assert page.locator('#title').inner_text()=='芦梢试织'
    page.locator('#library').select_option('clover')
    page.locator('#step').select_option('3')
    assert '第2次接入' in page.locator('#detail').inner_text()
    page.locator('#upload').set_input_files(fname)
    page.wait_for_function("document.querySelector('#title').textContent==='芦梢试织'")
    assert page.locator('#source').input_value()==edited
    assert 'r2.right' in page.locator('#joins').text_content()
    page.locator('#edit').click()
    bad=edited.replace('3 -left 3','3 +r1.right 3').replace('-tip 3 -right 3','-tip 3 +typo.ear 3',1)
    page.locator('#source').fill(bad)
    page.locator('#check').click()
    assert '尚未形成' in page.locator('#warnings').inner_text() and '全谱无' in page.locator('#warnings').inner_text()
    assert page.locator('#svg').is_disabled()
    page.screenshot(path=dest/'invalid.png')
    page.locator('#source').fill('R A ?')
    page.locator('#check').click()
    assert not page.locator('#work').is_visible() and '冒号' in page.locator('#warnings').inner_text()
    page.locator('#upload').set_input_files(fname)
    page.wait_for_function("document.querySelector('#title').textContent==='芦梢试织'")
    page.locator('#hide-code').click()
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mobile.goto(url+'/index.html')
    mobile.locator('#chart svg').wait_for()
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    mobile.screenshot(path=dest/'mobile.png',full_page=True)
    mobile.locator('#step').select_option('5')
    assert 'A0.right' in mobile.locator('#detail').inner_text()
    mobile.locator('#edit').click()
    assert mobile.locator('#source').is_visible()
    proof=browser.new_page(viewport={'width':790,'height':900},device_scale_factor=1)
    proof.goto(url+'/print-proof.svg')
    assert proof.locator('svg').count()==2
    proof.set_viewport_size({'width':760,'height':int(tree.getroot().attrib['height'])})
    proof.screenshot(path=dest/'print-open.png')
    assert not faults,faults
    print(json.dumps({'engine':browser.version,'desktop':'1366×900','mobile':'390×844','entry':'http://127.0.0.1:<port>/index.html','steps':['default 156 DS','select closure step #21','reverse #22 and back','chart #1','SVG download, parse and reopen','reed repeat 4 → 3, 92 → 72 DS','download and byte-exact reopen','local draft reload','shared join #2','future, unknown and syntax recovery','mobile width, select and edit'],'pageErrors':faults},ensure_ascii=False,indent=2))
    browser.close()
