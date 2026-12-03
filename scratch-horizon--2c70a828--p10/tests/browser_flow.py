"""Run the UI with Chromium. Supply --record DIRECTORY to capture a fresh run without replacing versioned evidence."""
import argparse
import hashlib
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import shutil
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--record', type=Path, metavar='DIRECTORY')
args = parser.parse_args()
if args.record:
    args.record.mkdir(parents=True,exist_ok=True)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def export(page, selector, path):
    with page.expect_download() as pending:
        page.locator(selector).click()
    pending.value.save_as(path)

def document(page):
    return page.evaluate("JSON.parse(localStorage.getItem('scratch-horizon:document:1'))")

def slider(page, selector, key):
    page.locator(selector).focus()
    page.keyboard.press(key)

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

with ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(QuietHandler,directory=ROOT)) as server, \
        sync_playwright() as pw, tempfile.TemporaryDirectory() as directory:
    base = 'http://127.0.0.1:' + str(server.server_port) + '/'
    threading.Thread(target=server.serve_forever,daemon=True).start()
    tmp = Path(directory)
    browser = pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome'),
                                 args=['--no-sandbox','--disable-dev-shm-usage'])
    context = browser.new_context(viewport={'width':1440,'height':1000},device_scale_factor=1)
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.goto(base)
    page.locator('#layers .layer').first.wait_for()
    page.evaluate('document.fonts.ready')
    if args.record:
        page.screenshot(path=args.record/'desktop.png',full_page=True)
        export(page,'#saveBtn',args.record/'lighthouse.json')
        export(page,'#png',args.record/'lighthouse.png')
    export(page,'#saveBtn',tmp/'before.json')
    initial=json.loads((tmp/'before.json').read_text())
    board=page.locator('#canvas')
    dest=board.bounding_box()
    def mark(fx,fy):
        board.click(position={'x':dest['width']*fx,'y':dest['height']*fy})
    for i in range(3):
        page.locator('[data-layer="'+str(i)+'"]').click()
        page.locator('[data-tool="draw"]').click()
        mark(.44+i*.04,.38)
        slider(page,'#depth','ArrowRight')
    edited=document(page)
    assert [len(l['points']) for l in edited['layers']]==[len(l['points'])+1 for l in initial['layers']]
    assert [l['radius'] for l in edited['layers']]==[l['radius']+1 for l in initial['layers']]
    page.locator('[data-tool="erase"]').click()
    mark(.52,.38)
    assert len(document(page)['layers'][2]['points'])<len(edited['layers'][2]['points'])
    page.locator('#undo').click()
    assert document(page)==edited
    page.locator('#redo').click()
    page.locator('#undo').click()
    phases=[]
    for i in range(3):
        page.locator('[data-go="'+str(i)+'"]').click()
        phases.append(document(page)['angle'])
    assert phases==[-32,0,32]
    slider(page,'#angle','ArrowLeft')
    page.locator('#append').click()
    assert document(page)['sequence']==[-32,0,32,31.9]
    page.locator('#play').click()
    page.wait_for_timeout(270)
    page.locator('#play').click()
    played=document(page)['angle']
    assert -32<=played<0
    for view in ('grooves','light','combined'):
        page.locator('[data-view="'+view+'"]').click()
        assert document(page)['view']==view
    page.locator('[data-go="1"]').click()
    page.locator('[data-tool="sweep"]').click()
    board.focus()
    page.keyboard.press('ArrowRight')
    assert document(page)['angle']==1
    page.mouse.move(dest['x']+dest['width']*.48,dest['y']+dest['height']*.47)
    page.mouse.down()
    page.mouse.move(dest['x']+dest['width']*.64,dest['y']+dest['height']*.47,steps=3)
    page.mouse.up()
    assert document(page)['angle']>10
    export(page,'#svg',tmp/'grooves.svg')
    svg=ET.parse(tmp/'grooves.svg')
    paths=svg.findall('.//{http://www.w3.org/2000/svg}path')
    assert len(paths)==sum(len(l['points']) for l in edited['layers'])
    export(page,'#saveBtn',tmp/'edition.json')
    export(page,'#png',tmp/'original.png')
    page.locator('#preset').select_option('blank')
    assert not any(l['points'] for l in document(page)['layers'])
    page.locator('#file').set_input_files(tmp/'edition.json')
    page.wait_for_function("document.querySelector('#status').textContent.includes('已载入')")
    export(page,'#png',tmp/'restored.png')
    assert digest(tmp/'original.png')==digest(tmp/'restored.png')
    restored=document(page)
    page.reload()
    assert document(page)==restored
    page.locator('#file').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{}'})
    page.wait_for_function("document.querySelector('#status').textContent.includes('打开失败')")
    assert document(page)==restored
    small=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,
                              reduced_motion='reduce')
    mobile=small.new_page();mobile.goto(base)
    mobile.evaluate('document.fonts.ready')
    assert mobile.evaluate('document.documentElement.scrollWidth')==390
    if args.record:
        mobile.screenshot(path=args.record/'mobile.png',full_page=True)
    mobile.locator('[data-tool="draw"]').tap()
    mobile.locator('[data-layer="0"]').tap()
    mobile.locator('#canvas').tap(position={'x':90,'y':90})
    assert len(document(mobile)['layers'][0]['points'])==len(initial['layers'][0]['points'])+1
    assert not errors,errors
    result={'browser':browser.version,'desktop':[1440,1000],'mobile':[390,844],
            'initial_counts':[len(l['points']) for l in initial['layers']], 'tested_phases':phases,
            'svg_arcs':len(paths),'replay_pause_phase':played,
            'snapshot_sha256':digest(tmp/'original.png'),'restored_sha256':digest(tmp/'restored.png'),
            'mobile_tap_count':len(document(mobile)['layers'][0]['points']),
            'error_import_recovered':True,'page_errors':errors}
    if args.record:
        (args.record/'browser.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    browser.close()
