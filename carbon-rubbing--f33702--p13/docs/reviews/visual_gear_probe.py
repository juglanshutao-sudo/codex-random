"""Independent browser exercise. Pass the Carbon Rubbing Atlas directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,json,hashlib,threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from PIL import Image
from playwright.sync_api import sync_playwright

def run(pw, url, tmp):
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    desk = browser.new_page(viewport={'width': 1152,'height': 780})
    desk.goto(url)
    desk.locator('#startBlank').click()
    desk.get_by_text('Chambered coil',exact=True).click()
    desk.locator('#paperRef').click()
    desk.locator('#seedValue').fill('0')
    desk.get_by_role('button',name='Place on table').click()
    desk.get_by_role('button',name='Broad',exact=True).click()
    desk.locator('#pressure').focus()
    desk.keyboard.press('End')
    def snap(p):
        return p.locator('#paper').evaluate('c=>c.toDataURL()')
    original=snap(desk)
    print('original blank',hashlib.sha256(original.encode()).hexdigest())
    desk.locator('#paper').focus()
    for key in ['Space','Shift+ArrowUp','Shift+ArrowLeft','ArrowDown','Escape']:
        desk.keyboard.press(key)
    worked = snap(desk)
    assert worked != original
    with desk.expect_download() as result:
        desk.locator('#save').click()
    job=tmp/'interchange.json'
    result.value.save_as(job)
    stored=json.loads(job.read_text())
    assert (stored['seed'],stored['plate'],stored['strokes'][0])==(0,'whorl',{'width':42,'points':[[500,500,1000],[500,430,1000],[430,430,1000],[430,448,1000]]})
    mob = browser.new_page(viewport={'width':320,'height':640},has_touch=True,is_mobile=True)
    mob.goto(url)
    mob.locator('#file').set_input_files(job)
    mob.wait_for_function("document.querySelector('#count').value==='1 stroke'")
    assert snap(mob)==worked
    assert mob.locator('#paperRef').inner_text()=='No. 0000'
    assert mob.evaluate('innerWidth===document.documentElement.scrollWidth')
    mob.locator('#replay').click()
    mob.wait_for_function("document.querySelector('#status').textContent.startsWith('Replay complete')")
    assert snap(mob)==worked
    with mob.expect_download() as result: mob.locator('#export').click()
    result.value.save_as(tmp/'print.png')
    import io,base64
    with Image.open(tmp/'print.png') as img,Image.open(io.BytesIO(base64.b64decode(worked.split(',',1)[1]))) as canvas:
        assert img.size==(800,616)
        assert img.crop((0,34,800,554)).convert('RGBA').tobytes()==canvas.convert('RGBA').tobytes()
    bad=dict(stored,seed=1000000)
    mob.locator('#file').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':json.dumps(bad).encode()})
    mob.wait_for_function("document.querySelector('#status').textContent.startsWith('Could not load')")
    assert snap(mob)==worked
    mob.locator('#fresh').click()
    assert snap(mob)==original
    mob.locator('#undo').click(); assert snap(mob)==worked
    mob.reload()
    mob.wait_for_function("document.querySelector('#count').value==='1 stroke'")
    assert snap(mob)==worked
    print('Browser',browser.version,'widths 1152/320; recipe',stored,'identical desktop/mobile/reloaded/export; invalid import preserves sheet')
    browser.close()

if __name__=='__main__':
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        with ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler,directory=Path(sys.argv[1]).resolve())) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try: run(pw, f'http://127.0.0.1:{server.server_port}/', Path(tmp))
            finally: server.shutdown()
