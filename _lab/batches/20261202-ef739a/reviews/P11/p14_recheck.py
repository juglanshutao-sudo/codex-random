"""Fresh browser context round trip of a real exported proof."""
import hashlib, json, sys
from pathlib import Path
from zipfile import ZipFile
from playwright.sync_api import sync_playwright

import functools, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
server = ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory=sys.argv[1]))
threading.Thread(target=server.serve_forever,daemon=True).start()
app = f'http://127.0.0.1:{server.server_port}/'
out = Path(sys.argv[2])
out.mkdir(exist_ok=True)
def export(page, filename):
    with page.expect_download() as download:
        page.locator('#export').click()
    archive = out / filename
    download.value.save_as(archive)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        return {n: z.read(n) for n in z.namelist()}

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--disable-dev-shm-usage'])
    def fresh():
        ctx=browser.new_context(reduced_motion='reduce', viewport={'width':390,'height':844},accept_downloads=True)
        pg=ctx.new_page()
        pg.goto(app)
        return pg
    page=fresh()
    page.locator('[data-study="shoal"]').click()
    page.locator('#art').scroll_into_view_if_needed()
    rect=page.locator('#art').bounding_box()
    x,y=rect['x']+60,rect['y']+60
    page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+47,y,steps=5);page.mouse.up()
    phase=page.locator('#phase').input_value()
    page.locator('#angle').press('ArrowLeft')
    page.locator('#zoom').click()
    assert page.locator('#art svg').get_attribute('viewBox')=='225 137.5 450 275'
    page.locator('[data-layer=b]').click()
    assert not page.locator('#a-shoal').is_visible()
    page.locator('#save').click()
    page.locator('#proof-name').fill('   ')
    page.locator('#save-form .solid').click()
    assert page.locator('#name-error').inner_text()
    assert not page.locator('#proof-name').evaluate('el => el.checkValidity()')
    print('Whitespace:',page.locator('#name-error').inner_text())
    page.locator('#proof-name').fill('Round-trip')
    page.locator('#save-form .solid').click()
    assert page.locator('#count').inner_text()=='1'
    original=export(page,'p11-final-original.zip')
    recipe=json.loads(original['recipe.json'])
    fractional=recipe['recipe']['phase']
    assert fractional!=round(fractional)
    freshpage=fresh()
    assert freshpage.locator('#count').inner_text()=='0'
    freshpage.locator('#archive').click()
    f=freshpage.locator('#import-file')
    f.set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
    freshpage.locator('#import-error').wait_for(state='visible')
    print('Invalid:',freshpage.locator('#import-error').inner_text())
    assert freshpage.locator('#study-title').inner_text()=='Lunar relay'
    f.set_input_files(out/'p11-final-original.zip')
    freshpage.locator('#archive-dialog').wait_for(state='hidden')
    assert freshpage.locator('#study-title').inner_text()=='Tidal hinge'
    assert freshpage.locator('#phase').input_value()==phase
    again=export(freshpage,'p11-final-reopened.zip')
    assert original==again
    freshpage.locator('#archive').click()
    f.set_input_files({'name':'recipe.json','mimeType':'application/json','buffer':again['recipe.json']})
    freshpage.locator('#archive-dialog').wait_for(state='hidden')
    assert export(freshpage,'p11-final-json.zip')==original
    print('Chromium',browser.version,'phase',repr(fractional),'recipe and both SVGs identical after ZIP and JSON reopen')
    print('original sha256',hashlib.sha256((out/'p11-final-original.zip').read_bytes()).hexdigest())
    browser.close()
