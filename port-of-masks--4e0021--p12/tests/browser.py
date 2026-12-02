"""Exercise the actual single-device relay and independently rasterize its print."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--record', action='store_true', help='write screenshots and demo exports into evidence')
args = parser.parse_args()
ns = {'s': 'http://www.w3.org/2000/svg'}

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()

with TemporaryDirectory(prefix='port-masks-browser-') as tmp, sync_playwright() as pw:
    tmp = Path(tmp)
    output = ROOT/'evidence' if args.record else tmp
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    print('Chromium', browser.version)
    for label, w, h in [('desktop',1280,850), ('small',390,844)]:
        ctx = browser.new_context(viewport={'width':w, 'height':h}, has_touch=(w<500),
                                  reduced_motion='reduce', accept_downloads=True)
        pg = ctx.new_page()
        errors = []
        pg.on('pageerror', lambda err: errors.append(str(err)))
        pg.on('dialog', lambda dialog: dialog.accept())
        pg.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        def action(name): return pg.locator('[data-do="'+name+'"]').first
        def snap(name): pg.screenshot(path=output/(name+'.png'), full_page=True)
        def picked_save(action_name, filename):
            with pg.expect_download() as event: action(action_name).click()
            event.value.save_as(filename)
        assert pg.title().startswith('Port of Masks')
        assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth')
        snap(label)
        pg.locator('#board').focus()
        pg.keyboard.press('ArrowLeft')
        pg.keyboard.press('Space')
        for k in ['Shift+ArrowRight','Shift+ArrowDown','Shift+ArrowRight','ArrowUp']: pg.keyboard.press(k)
        pg.keyboard.press('Space')
        assert pg.locator('#board [data-marks] path').count()==1
        if label=='desktop': snap('keyboard')
        action('undo').click()
        assert pg.locator('#board [data-marks] path').count()==0
        pg.locator('#block').select_option('1')
        action('undo').click()
        assert pg.locator('#block').input_value()=='0'
        pg.locator('#seam').select_option('2')
        b=pg.locator('#board').bounding_box()
        if label=='small':
            pg.touchscreen.tap(b['x']+13,b['y']+23)
            assert pg.locator('#board [data-marks] circle').count()==1
        pg.mouse.move(b['x']+12,b['y']+17)
        pg.mouse.down()
        pg.mouse.move(b['x']+b['width']+40,b['y']+b['height']+20,steps=9)
        pg.mouse.up()
        private=pg.locator('#board [data-marks] path').get_attribute('d')
        assert private.endswith('360 160')
        action('seal').click()
        assert pg.locator('#app svg, #board, [data-marks], #block').count()==0
        assert pg.locator('#galleryNav').is_disabled()
        pg.reload()
        assert 'Pass the sheet' in pg.locator('#app').inner_text()
        handoff=tmp/(label+'-handoff.json')
        picked_save('save',handoff)
        assert json.loads(handoff.read_text())['stage']=='closed'
        if label=='desktop': snap('handoff')
        pg.locator('#file').set_input_files(handoff)
        pg.wait_for_selector('#notice:text("Drawing opened.")')
        assert pg.locator('#app svg').count()==0
        action('open').click()
        assert pg.locator('#board [data-marks] path').count()==0
        assert private not in pg.locator('#board').inner_html()
        assert pg.locator('#block').input_value()=='-1' and action('seal').is_disabled()
        incoming=pg.locator('#board g[data-plate] path').evaluate_all('(els)=>els.map(e=>e.getAttribute("d"))')
        assert incoming[:2]==['M116 -1v12','M198 -1v12'], incoming
        pg.locator('#block').select_option('1')
        pg.locator('#seam').select_option('3')
        action('seal').click()
        action('open').click()
        pg.locator('#block').select_option('2')
        action('seal').click()
        assert 'Gather at the table' in pg.locator('#app').inner_text()
        action('open').click()
        pg.locator('#editionName').fill('Salt Ribbon')
        assert pg.locator('.proofPaper title').text_content()=='Salt Ribbon'
        pg.reload()
        assert pg.locator('#editionName').input_value()=='Salt Ribbon'
        pg.locator('#editionName').fill('')
        assert pg.locator('.proofPaper title').text_content()=='Harbour visitor'
        pg.locator('#editionName').fill('Squall & Lamp')
        pg.locator('#editionName').press('Tab')
        proof=output/'relay.svg' if label=='desktop' else tmp/'small.svg'
        picked_save('print',proof)
        svg=ET.parse(proof)
        assert svg.getroot().attrib['width']=='210mm'
        assert svg.find('s:title',ns).text=='Squall & Lamp'
        assert len(svg.findall('.//s:clipPath',ns))==3
        assert private in proof.read_text()
        edition=output/'relay.json' if label=='desktop' else tmp/'small.json'
        picked_save('save',edition)
        pg.reload()
        assert pg.locator('#editionName').input_value()=='Squall & Lamp'
        action('new').click()
        pg.locator('#file').set_input_files(edition)
        pg.wait_for_selector('#editionName')
        assert pg.locator('#editionName').input_value()=='Squall & Lamp'
        pg.locator('#file').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':b'{}'})
        pg.wait_for_selector('#notice:text("Could not open")')
        assert pg.locator('#editionName').input_value()=='Squall & Lamp'
        pg.locator('#galleryNav').click()
        action('act1').click()
        assert 'Count each gap' in pg.locator('.score').inner_text()
        assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth')
        # Use fresh gallery page state to avoid the previous failed-import toast.
        pg.wait_for_selector('#notice:empty',timeout=8000,state='attached')
        snap(label+'-procession')
        lineup=output/'procession.svg' if label=='desktop' else tmp/'small-lineup.svg'
        picked_save('lineup',lineup)
        assert len(ET.parse(lineup).findall('.//s:clipPath',ns))==9
        assert not errors,errors
        print(label,w,h,'pointer, keyboard stroke/undo, block undo, two handoffs, hidden geometry, boundary clamp, reload, file round-trip, invalid file, reveal and 3-performer broadside PASS')
        ctx.close()
    ctx = browser.new_context(viewport={'width':1280,'height':850})
    pg = ctx.new_page()
    pg.goto(f'http://127.0.0.1:{server.server_port}/index.html')
    def tab_to(selector):
        for _ in range(35):
            if pg.locator(selector).evaluate('(el)=>el===document.activeElement'): return
            pg.keyboard.press('Tab')
        raise AssertionError(f'Could not reach {selector} by Tab')
    for i in range(3):
        tab_to('#board')
        pg.keyboard.press('Space')
        pg.keyboard.press('Shift+ArrowDown')
        pg.keyboard.press('Shift+ArrowRight')
        pg.keyboard.press('Space')
        assert pg.locator('#board [data-marks] path').count()==1
        tab_to('[data-do=seal]')
        pg.keyboard.press('Enter')
        assert not pg.locator('#board').count()
        tab_to('[data-do=open]')
        pg.keyboard.press('Enter')
    tab_to('#editionName')
    pg.keyboard.press('Control+a')
    pg.keyboard.type('W'*48)
    pg.keyboard.press('Tab')
    label_node=pg.locator('.proofPaper text[textLength]')
    assert 333 < label_node.evaluate('el=>el.getComputedTextLength()') < 337
    print('All three folds authored, sealed, passed, revealed and named entirely by keyboard; 48-letter title fits proof.')
    ctx.close()
    browser.close()
    png=output/'relay-render.png'
    subprocess.run(['inkscape',str(output/'relay.svg' if args.record else tmp/'small.svg'),
                    '--export-width=420','--export-filename='+str(png)],check=True,capture_output=True)
    rgb=Image.open(png).convert('RGB')
    assert rgb.size==(420,594),rgb.size
    assert len(rgb.getcolors(1000000))>100
    print('Independent Inkscape render:',rgb.size,'colours',len(rgb.getcolors(1000000)))
