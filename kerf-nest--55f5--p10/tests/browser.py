"""Exercise the served workbench and the downloaded SVG in Chromium."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import json
import sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path('/tmp/kerfnest-browser')
OUT.mkdir(exist_ok=True, parents=True)
class Silent(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

@contextmanager
def served(directory=ROOT):
    httpd = ThreadingHTTPServer(('127.0.0.1', 0), partial(Silent, directory=str(directory)))
    worker = Thread(target=httpd.serve_forever, daemon=True)
    worker.start()
    try: yield f'http://127.0.0.1:{httpd.server_port}'
    finally:
        httpd.shutdown()
        httpd.server_close()
        worker.join()

with served() as url, sync_playwright() as pw, TemporaryDirectory() as temp:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    desk = browser.new_page(viewport={'width':1400,'height':900},device_scale_factor=1)
    errors=[]
    desk.on('pageerror', lambda error:errors.append(str(error)))
    desk.goto(url)
    count=desk.locator('#fingers')
    assert count.evaluate('el => el.validity.valid')
    count.press('ArrowUp')
    assert count.input_value()=='9'
    count.press('ArrowDown')
    assert count.input_value()=='7'
    for endpoint,key in [('3','ArrowDown'),('51','ArrowUp')]:
        count.fill(endpoint)
        count.press(key)
        assert count.input_value()==endpoint and count.evaluate('el => el.validity.valid')
    count.fill('7')
    desk.locator('#width').fill('135')
    desk.locator('#panel').select_option('Front')
    assert desk.locator('#outside').inner_text()=='141 × 86 × 61 mm'
    desk.locator('#fingers').fill('6')
    assert desk.locator('#download').is_disabled() and desk.locator('#error').is_visible()
    desk.locator('#fingers').fill('9')
    desk.reload()
    assert desk.locator('#width').input_value()=='135' and desk.locator('#fingers').input_value()=='9'
    desk.locator('[data-panel="Front"] path').click()
    assert desk.locator('#panel').input_value()=='Front'
    desk.evaluate('document.fonts.ready')
    desk.screenshot(path=OUT/'desktop.png')
    desk.locator('#assemblyview').click()
    assert desk.locator('#view-title').inner_text()=='EXPLODED ASSEMBLY'
    desk.screenshot(path=OUT/'assembly.png')
    with desk.expect_download() as dl: desk.locator('#download').click()
    file=Path(temp)/dl.value.suggested_filename
    dl.value.save_as(file)
    artifact=browser.new_page()
    with served(temp) as exported:
        artifact.goto(exported + "/" + file.name)
    survey=artifact.evaluate('''() => {
        const svg=document.documentElement, view=svg.viewBox.baseVal;
        return {width:svg.getAttribute('width'),height:svg.getAttribute('height'),view:[view.width,view.height],
            paths:[...svg.querySelectorAll('path')].map(p=>({id:p.id,closed:p.getAttribute('d').endsWith('Z'),length:p.getTotalLength(),bounds:[p.getBBox().x,p.getBBox().y,p.getBBox().width,p.getBBox().height]}))};
    }''')
    assert all(str(survey[k]).endswith('mm') and abs(float(survey[k][:-2])-survey['view'][i])<0.0001 for i,k in enumerate(['width','height']))
    assert len(survey['paths'])==6 and all(p['closed'] and p['length']>0 for p in survey['paths'])
    assert len(set(p['id'] for p in survey['paths']))==6
    desk.locator('#reset').click()
    assert desk.locator('#width').input_value()=='120'
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mobile.goto(url)
    mobile.locator('#depth').fill('72')
    mobile.locator('#depth').blur()
    mobile.locator('#panel').select_option('Base')
    assert mobile.locator('#outside').inner_text()=='126 × 78 × 61 mm'
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    mobile.evaluate('window.scrollTo(0,0)')
    mobile.screenshot(path=OUT/'mobile.png',full_page=True)
    mobile.locator('#assemblyview').tap()
    assert mobile.locator('#assemblyview').get_attribute('aria-pressed')=='true'
    assert not errors, errors
    browser.close()
    print(json.dumps({'desktop':'1400x900','mobile':'390x844','errors':errors,'restored':True,'reopened':survey},indent=2))
