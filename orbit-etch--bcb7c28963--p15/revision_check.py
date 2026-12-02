"""Check the precision and conditional plate features through public browser controls."""
import functools
import hashlib
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from PIL import Image

root=Path(__file__).resolve().parent
out=Path(os.environ.get('ORBIT_EVIDENCE',root/'evidence'))
out.mkdir(parents=True,exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def digest(data):
    return hashlib.sha256(data).hexdigest()

def upload(page,recipe):
    page.locator('#file').set_input_files({'name':'precision.orbit.json','mimeType':'application/json',
                                            'buffer':json.dumps(recipe).encode()})
    expect(page.locator('#notice')).to_contain_text('已打开')
    expect(page.locator('#readout')).to_contain_text('取景外')

server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    pg=browser.new_page(viewport={'width':1366,'height':900})
    pg.goto(f'http://127.0.0.1:{server.server_port}/')
    pg.locator('#art[data-job]').wait_for()
    original=json.loads((root/'presets.json').read_text())[0]
    recipe=dict(original,format='orbit-etch',version=1,density=0.74,exposure=0.513)
    upload(pg,recipe)
    for field in ['density','exposure']:
        control=pg.locator('#'+field)
        actual=control.input_value()
        assert float(actual)==recipe[field], f'{field} shows {actual} but project uses {recipe[field]}'
        expect(pg.locator('#'+field+'Out')).to_contain_text(str(recipe[field]))
    expect(pg.locator('#readout')).to_contain_text('380,952')
    def export_print():
        pg.locator('#export').click()
        pg.locator('#size').select_option('1300')
        with pg.expect_download(timeout=60000) as dl:
            pg.locator('#download').click()
        data=Path(dl.value.path()).read_bytes()
        pg.locator('#cancel').click()
        return data
    def save_recipe(name):
        with pg.expect_download() as dl:
            pg.locator('#save').click()
        dl.value.save_as(out/name)
        return json.loads((out/name).read_text())
    assert save_recipe('precision.orbit.json')==recipe
    # Reopening even longer decimal values must preserve the printed readout.
    precise=dict(recipe,density=0.7400000000000001,exposure=0.5130000000000001)
    upload(pg,precise)
    for key in ['density','exposure']:
        expect(pg.locator('#'+key+'Out')).to_contain_text(str(precise[key]))
    assert json.loads(pg.evaluate("localStorage.getItem('orbit-etch.shelf.v1')"))['shelf']['tidebook']['density']==precise['density']
    upload(pg,recipe)
    image=export_print()
    (out/'precision-print.png').write_bytes(image)
    full=pg.locator('#art').evaluate('el=>el.toDataURL()')
    pg.get_by_label('只看变换 B 的落点').click()
    expect(pg.locator('#diagnosis')).to_contain_text('变换 B 访问')
    b_text=pg.locator('#diagnosis').inner_text()
    assert pg.locator('#art').evaluate('el=>el.toDataURL()')!=full
    pg.screenshot(path=out/'layer-B.png',full_page=True)
    assert export_print()==image, 'Layer view must still export the full plate'
    pg.reload();expect(pg.locator('#readout')).to_contain_text('380,952')
    pg.locator('#file').set_input_files(out/'precision.orbit.json')
    expect(pg.locator('#notice')).to_contain_text('已打开')
    assert export_print()==image, 'Imported precision file changed the print'
    cycle=dict(recipe,weights=[[0,1,0,0],[1,0,0,0],[0,0,1,0],[0,0,0,1]])
    upload(pg,cycle)
    expect(pg.locator('#diagnosis')).to_contain_text('A → B → A')
    expect(pg.locator('#diagnosis')).to_contain_text('2 个像素')
    cycle_text=pg.locator('#diagnosis').inner_text()
    assert save_recipe('two-cycle.orbit.json')==cycle
    two=export_print()
    (out/'two-cycle.png').write_bytes(two)
    with Image.open(out/'two-cycle.png') as im:
        assert im.size==(1300,1100)
        colors=im.convert('RGB').getcolors(im.width*im.height)
        assert sum(n for n,c in colors if c!=(238,240,223))==2
    pg.get_by_label('只看变换 D 的落点').click()
    expect(pg.locator('#diagnosis')).to_contain_text('访问 0 次')
    upload(pg,recipe)
    pg.locator('#file').set_input_files(out/'two-cycle.orbit.json')
    expect(pg.locator('#readout')).to_contain_text('取景外')
    assert export_print()==two
    ones=dict(cycle,weights=[[1,0,0,0]]*4)
    upload(pg,ones);expect(pg.locator('#diagnosis')).to_contain_text('自环')
    clipped=dict(ones,bounds=[10,10,12,12])
    upload(pg,clipped);expect(pg.locator('#diagnosis')).to_contain_text('全部落在取景外')
    upload(pg,recipe)
    pg.set_viewport_size({'width':390,'height':844})
    pg.locator('#seed').scroll_into_view_if_needed()
    pg.locator('#exposure').focus();pg.keyboard.press('ArrowRight')
    expect(pg.locator('#exposureOut')).to_contain_text('0.52')
    expect(pg.locator('#miniName')).to_contain_text('全版')
    pg.screenshot(path=out/'mobile-edit.png')
    summary={'chromium':browser.version,'density':recipe['density'],'exposure':recipe['exposure'],
             'samples':380952,'b_layer_observed':b_text,'cycle_observed':cycle_text,
             'precision_full_png_sha256':digest(image),'cycle_full_png_sha256':digest(two),
             'size':[1300,1100],'cycle_nonpaper_pixels':2,
             'checks':['exact controls and readouts','long decimals retained','layer differs from print',
                       'export full from isolated layer','re-import and byte-identical full prints',
                       'two-cycle','unreachable state','absorbing state','cropped walk','mobile keyboard increment']}
    (out/'revision.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    browser.close()
server.shutdown()
