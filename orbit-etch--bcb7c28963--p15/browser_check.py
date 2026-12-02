"""Exercise the real workspace, persist its outputs, and decode the high-resolution print."""
import functools
import hashlib
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parent
out = Path(os.environ.get('ORBIT_EVIDENCE',root/'evidence'))
out.mkdir(exist_ok=True,parents=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
server = ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=root))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    context=browser.new_context(viewport={'width':1366,'height':900})
    page=context.new_page()
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    def ready():
        expect(page.locator('#readout')).to_contain_text('取景外')
    def stamp():
        ready()
        return hashlib.sha256(page.locator('#art').evaluate('el=>el.toDataURL()').encode()).hexdigest()
    page.goto(url);ready()
    page.screenshot(path=out/'desktop.png',full_page=True)
    initial=stamp()
    page.get_by_label('A 到 B 权重').fill('14')
    changed=stamp()
    assert initial!=changed
    for label in 'ABCD':
        page.get_by_label('A 到 '+label+' 权重').fill('0')
    expect(page.locator('#export')).to_be_disabled()
    expect(page.locator('#readout')).to_contain_text('A 行')
    page.get_by_label('A 到 B 权重').fill('2')
    page.locator('[data-tab=maps]').click();page.get_by_label('变换 B',exact=True).click()
    page.get_by_label('系数 a').fill('1.1')
    expect(page.locator('#save')).to_be_disabled()
    page.get_by_label('系数 a').fill('0.45');ready()
    page.locator('#seed').fill('424242')
    page.locator('#density').fill('1.5');page.locator('#exposure').fill('1.32')
    page.get_by_label('深墨',exact=True).fill('#660c37')
    final=stamp()
    with page.expect_download() as d:
        page.locator('#save').click()
    d.value.save_as(out/'example.orbit.json')
    saved=json.loads((out/'example.orbit.json').read_text())
    assert saved['maps'][1][0]==.45 and saved['inks'][2]=='#660c37' and saved['seed']==424242
    page.close();page=context.new_page();page.goto(url);assert stamp()==final
    page.get_by_role('button',name='切换印版 Burr').click();assert stamp()!=initial
    page.locator('#file').set_input_files(out/'example.orbit.json');expect(page.locator('#notice')).to_contain_text('已打开')
    assert stamp()==final
    page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
    expect(page.locator('#notice')).to_contain_text('打开失败');assert stamp()==final
    page.locator('#export').click()
    with page.expect_download(timeout=60000) as d:
        page.locator('#download').click()
    d.value.save_as(out/'example-2600.png')
    with Image.open(out/'example-2600.png') as img:
        img.load();assert img.size==(2600,2200) and img.format=='PNG'
        assert img.getextrema()[0][0]<img.getextrema()[0][1]
    page.keyboard.press('Escape')
    mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True)
    mobile.goto(url);mobile.locator('#art[data-job]').wait_for()
    mobile.screenshot(path=out/'mobile.png',full_page=True)
    mobile.get_by_role('button',name='切换印版 Slipway').tap()
    expect(mobile.locator('#name')).to_contain_text('Slipway')
    for width in [320,390,700,768,1000,1440]:
        mobile.set_viewport_size({'width':width,'height':844})
        assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors,errors
    summary={'chromium':browser.version,'preview_original':initial,'edited_weights':changed,'portable_project':final,
             'high_resolution':[2600,2200],'export_bytes':(out/'example-2600.png').stat().st_size,
             'export_sha256':hashlib.sha256((out/'example-2600.png').read_bytes()).hexdigest(),
             'tested_widths':[320,390,700,768,1000,1440],'page_errors':errors}
    (out/'browser.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
    browser.close()
server.shutdown()
