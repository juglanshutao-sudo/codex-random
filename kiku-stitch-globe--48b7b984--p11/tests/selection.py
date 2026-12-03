"""Exercise active group, selected round and history in an actual Chromium page."""
import argparse, json, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

args=argparse.ArgumentParser()
args.add_argument('--url',default='http://127.0.0.1:8811')
parsed=args.parse_args()
with sync_playwright() as api:
    browser=api.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page()
    page.goto(parsed.url)
    def selection(group, row):
        assert page.locator('#'+group.lower()).get_attribute('aria-pressed')=='true',page.locator('#rowLabel').inner_text()
        sel=page.locator('#rows [aria-pressed=true]')
        if row is None:
            assert sel.count()==0
        else:
            assert sel.count()==1 and sel.inner_text()==f'{group} {row:02}'
    selection('A',1)
    page.locator('#remove').click();selection('B',1)
    page.locator('#undo').click();selection('A',1)
    page.locator('#redo').click();selection('B',1)
    page.reload();selection('B',1)
    fixture=json.loads((Path(__file__).resolve().parents[1]/'examples/cinnabar.kiku.json').read_text())
    fixture['rows']=[fixture['rows'][1]];fixture['name']='单组测试'
    page.locator('#file').set_input_files({'name':'single.json','mimeType':'application/json','buffer':json.dumps(fixture).encode()})
    page.get_by_role('heading',name='单组测试').wait_for();selection('B',1)
    page.locator('#a').click();selection('A',None)
    assert all(page.locator('#'+key).is_disabled() for key in ['up','down','remove','gap','color'])
    page.locator('#near').focus();page.keyboard.press('ArrowRight');selection('A',None)
    page.locator('#add').click();selection('A',2)
    page.locator('#undo').click();selection('A',None)
    page.locator('#redo').click();selection('A',2)
    page.locator('#up').click();selection('A',1)
    page.locator('#undo').click();selection('A',2)
    page.locator('#redo').click();selection('A',1)
    page.locator('#remove').click();selection('B',1)
    print(json.dumps({'scenario':'delete / undo / redo / reload / import / empty group / add / reorder','checks':15,'lastActiveGroup':'B','lastSelectedRound':1}))
    browser.close()
