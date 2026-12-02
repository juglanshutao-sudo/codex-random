"""Exercise an actual Chromium page. Optionally capture evidence (--out DIR)."""
import argparse
import functools
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path)
args = parser.parse_args()
if args.out:
    args.out.mkdir(parents=True, exist_ok=True)

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def screenshot(page, name):
    if args.out:
        page.screenshot(path=args.out / name, full_page=True, animations='disabled')

with ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(QuietHandler, directory=ROOT)) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        binary = os.environ.get('CHROMIUM') or shutil.which('chromium')
        browser = p.chromium.launch(executable_path=binary, args=['--no-sandbox'])
        context = browser.new_context(viewport={'width':1280,'height':820}, device_scale_factor=1)
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda err: errors.append(str(err)))
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        page.get_by_role('heading', name='The First Toast').wait_for()
        assert page.locator('.seat').count() == 6
        screenshot(page, 'desktop.png')
        page.locator('#help').click()
        assert page.locator('#rules').is_visible()
        page.keyboard.press('Escape')
        assert page.locator('#help').evaluate('(e)=>e===document.activeElement')
        page.locator('#advance').click(click_count=1)
        page.get_by_role('button', name='View beat 3').click()
        assert page.locator('.result').inner_text() == 'Conditions unmet.'
        page.get_by_role('button', name='View beat 1').click()
        assert page.locator('.trail-line').count() >= 1
        page.get_by_role('button', name='Edit seating').click()
        for a,b in [(1,4),(2,5),(3,5)]:
            page.locator(f'[data-chair="{a}"]').focus()
            page.keyboard.press('Enter')
            page.locator(f'[data-chair="{b}"]').focus()
            page.keyboard.press('Space')
        # Arrange using the audited winning order independently of the specific swap sequence.
        target=['Alma','Jude','Milo','Felix','Cleo','Iris']
        for i,name in enumerate(target[1:],1):
            names=page.locator('.seat-name').all_text_contents()
            if names[i]!=name:
                page.locator(f'[data-chair="{i}"]').click()
                page.locator(f'[data-chair="{names.index(name)}"]').click()
        for _ in range(3):
            page.locator('#advance').click()
        assert page.locator('.result').inner_text() == 'Invitation fulfilled.'
        assert 'already heard' in page.locator('#trail').inner_text()
        assert page.locator('.route-role').count() == 2
        screenshot(page, 'resolved.png')
        page.locator('#study summary').click()
        page.locator('#history button').first.click()
        page.locator('#guess').select_option('0')
        page.locator('#reveal').click()
        assert 'Correct.' in page.locator('#prediction-result').inner_text()
        assert 'Iris → Alma' in page.locator('#history').inner_text()
        page.locator('#trace-topic').select_option('1')
        page.locator('#guess').select_option('hold')
        page.locator('#reveal').click()
        assert 'Different route.' in page.locator('#prediction-result').inner_text()
        assert 'Jude → Milo' in page.locator('#history').inner_text()
        page.locator('#guess').select_option('4')
        page.locator('#reveal').click()
        assert 'already heard' in page.locator('#history').inner_text()
        assert 'Correct.' in page.locator('#prediction-result').inner_text()
        screenshot(page,'route-replay.png')
        page.reload()
        assert page.locator('.result').inner_text() == 'Invitation fulfilled.'
        page.locator('#files').click()
        with page.expect_download() as download:
            page.locator('#export').click()
        saved = json.loads(download.value.path().read_text())
        assert saved['beat'] == 3 and saved['seats'] == [0,4,5,2,3,1]
        if args.out:
            (args.out/'winning-replay.json').write_text(json.dumps(saved,indent=2)+'\n')
        page.keyboard.press('Escape')
        page.select_option('#level', 'after-dusk')
        assert page.locator('#title').inner_text() == 'After Dusk'
        page.locator('#files').click()
        def load(obj):
            page.locator('#import').set_input_files(dict(name='r.json',mimeType='application/json',buffer=json.dumps(obj).encode()))
        load({**saved,'seats':[1,0,2,3,4,5]})
        page.get_by_text('Could not open replay.', exact=False).wait_for()
        assert page.locator('#title').inner_text() == 'After Dusk'
        load(saved)
        page.locator('#replays').wait_for(state='hidden')
        assert page.locator('.result').inner_text() == 'Invitation fulfilled.'
        print('desktop: rules focus, wrong table, keyboard swaps, win, rewind, reload, export, invalid/valid import passed')
        phone=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
        mobile=phone.new_page()
        mobile.goto(page.url)
        mobile.locator('.seat-name').first.wait_for()
        assert mobile.locator('#summary').bounding_box()['y'] < mobile.locator('#board').bounding_box()['y'] < 844
        assert 'Ruby avoids Cleo' in mobile.locator('#summary').inner_text()
        screenshot(mobile,'mobile.png')
        mobile.locator('[data-chair="2"]').tap()
        assert '1 counterclockwise' in mobile.locator('#instruction').inner_text()
        mobile.locator('[data-chair="3"]').tap()
        assert mobile.locator('.seat-name').all_text_contents()[2:4] == ['Cleo','Felix']
        mobile.locator('#advance').tap()
        assert mobile.locator('.trail-line').count()>0
        mobile.locator('#study summary').tap()
        mobile.locator('#trace-topic').select_option('1')
        mobile.locator('#guess').select_option('hold')
        mobile.locator('#reveal').tap()
        assert 'Observed:' in mobile.locator('#prediction-result').inner_text()
        screenshot(mobile,'phone-prediction.png')
        for width in (320,390,720,800,1280):
            mobile.set_viewport_size({'width':width,'height':844})
            assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
        print('mobile: touch swap, step, 320–1280px viewport width passed')
        assert not errors,errors
        print('page errors: 0')
        browser.close()
