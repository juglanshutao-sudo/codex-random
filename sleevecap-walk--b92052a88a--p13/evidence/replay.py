"""Exercise the offline page. Run python evidence/replay.py [--capture] from the project."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import json
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
BASE=Path(__file__).resolve().parents[1]
OUT=BASE/'evidence'
def run():
    capture='--capture' in sys.argv
    with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(BASE))) as server, sync_playwright() as p, tempfile.TemporaryDirectory() as t:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
        page=browser.new_page(viewport={'width':1320,'height':960},device_scale_factor=1)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
        assert page.locator('#rows tr').count()==4
        if capture:page.screenshot(path=OUT/'desktop.png',full_page=True)
        # Physically drag a handle in the active cap span.
        handle=page.get_by_role('button',name='Cap vertex 2',exact=True)
        box=handle.bounding_box();x,y=box['x']+box['width']/2,box['y']+box['height']/2
        before=page.locator('#capLen').inner_text()
        page.mouse.move(x,y);page.mouse.down();page.mouse.move(x,y-13,steps=4);page.mouse.up()
        after=page.locator('#capLen').inner_text();assert before!=after
        page.get_by_role('button',name='Cap vertex 2',exact=True).press('ArrowUp')
        page.locator('#walk').fill('80');assert page.locator('#pct').inner_text()=='80%'
        with page.expect_download() as saved:page.locator('#save').click()
        saved.value.save_as(Path(t)/'edited.json')
        user=json.loads((Path(t)/'edited.json').read_text());assert user['cap']['edges'][1]['to'][1]<25
        page.locator('#preset').select_option(index=1)
        assert '2 outside' in page.locator('#summary').inner_text()
        if capture:page.screenshot(path=OUT/'local-mismatch.png',full_page=True)
        page.get_by_role('spinbutton',name='Front to Shoulder maximum').fill('8')
        page.get_by_role('spinbutton',name='Front to Shoulder maximum').press('Tab')
        assert '1 outside' in page.locator('#summary').inner_text()
        page.locator('#file').set_input_files(Path(t)/'edited.json')
        assert len(json.loads(page.locator('#source').input_value())['cap']['edges'])==4
        assert json.loads(page.locator('#source').input_value())==user
        with page.expect_download() as exported:page.locator('#print').click()
        exported.value.save_as(Path(t)/'scale.svg')
        assert 'Print at 100%' in (Path(t)/'scale.svg').read_text()
        page.locator('#preset').select_option(index=0)
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        if capture:page.screenshot(path=OUT/'narrow.png',full_page=True)
        page.locator('#editor summary').click()
        page.locator('#source').fill('{}');page.locator('#apply').click()
        assert 'units' in page.locator('#msg').inner_text() and page.locator('#rows tr').count()==4
        assert not errors,errors
        result={'browser':browser.version,'desktop':'1320×960','narrow':'390×844','initial_section':before,'after_drag':after,'cursor':'80%','edited_vertex':user['cap']['edges'][1]['to'],'zero_total_outside':2,'after_target_edit_outside':1,'reopened_geometry_equal':True,'svg_downloaded':True,'narrow_overflow':False,'invalid_json_preserves_geometry':True}
        if capture:(OUT/'interaction.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result));browser.close();server.shutdown()
if __name__=='__main__':run()
