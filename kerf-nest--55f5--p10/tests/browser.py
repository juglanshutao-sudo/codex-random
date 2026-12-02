"""Exercise the served workbench and the downloaded SVG in Chromium."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from zipfile import ZipFile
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
    for field,value in {'width':'7.0007','depth':'69','height':'47','thickness':'4','kerf':'1','fingers':'7'}.items():
        desk.locator('#'+field).fill(value)
    with desk.expect_download() as dl: desk.locator('#download').click()
    precise=Path(temp)/dl.value.suggested_filename
    dl.value.save_as(precise)
    with served(temp) as exported:
        artifact.goto(exported+'/'+precise.name)
    edge_report=artifact.evaluate('''() => Array.from(document.querySelectorAll('path'),p=>{
        const points=p.getAttribute('d').match(/[ML][^MLZ]+/g).map(s=>s.slice(1).trim().split(' ').map(n=>Math.fround(Number(n))));
        const lengths=points.map(([x,y],i)=>{const [a,b]=points[(i+1)%points.length];return Math.hypot(x-a,y-b)});
        return {id:p.id,vertices:points.length,shortest:Math.min(...lengths)};
    })''')
    assert len(edge_report)==6 and min(p['shortest'] for p in edge_report)>0
    assert sum(p['vertices'] for p in edge_report)==312
    desk.locator('#reset').click()
    assert desk.locator('#width').input_value()=='120'
    desk.locator('#cutview').click()
    desk.locator('#fit').check()
    desk.locator('#stock-width').fill('105')
    desk.locator('#stock-height').fill('165')
    assert desk.locator('#stock-status').inner_text()=='5 sheets · all 6 panels fit'
    desk.locator('#rotate').uncheck()
    assert desk.locator('#download').is_disabled() and 'Lid needs' in desk.locator('#stock-error').inner_text()
    desk.locator('#rotate').check()
    desk.reload()
    assert desk.locator('#fit').is_checked() and desk.locator('#stock-width').input_value()=='105'
    desk.locator('#panel').select_option('Right')
    assert desk.locator('#page').input_value()=='4'
    desk.locator('#assemblyview').click()
    desk.locator('#page').select_option('1')
    assert desk.locator('#cutview').get_attribute('aria-pressed')=='true'
    assert desk.locator('#panel').input_value()=='Base'
    with desk.expect_download() as dl: desk.locator('#download').click()
    multi=Path(temp)/dl.value.suggested_filename
    dl.value.save_as(multi)
    files=[]
    with ZipFile(multi) as archive, served(temp) as exported:
        assert archive.testzip() is None and len(archive.namelist())==5
        for name in archive.namelist():
            assert Path(name).name==name and name.endswith('.svg')
            (Path(temp)/name).write_bytes(archive.read(name))
            artifact.goto(exported+'/'+name)
            item=artifact.evaluate('''() => ({width:document.documentElement.getAttribute("width"),height:document.documentElement.getAttribute("height"),paths:Array.from(document.querySelectorAll("path"),p=>({id:p.id,closed:p.getAttribute("d").endsWith("Z"),x:p.getBBox().x,y:p.getBBox().y,w:p.getBBox().width,h:p.getBBox().height}))})''')
            assert item['width']=='105mm' and item['height']=='165mm'
            for part in item['paths']:
                assert part['closed'] and part['x']>=4.999 and part['y']>=4.999
                assert part['x']+part['w']<=100.001 and part['y']+part['h']<=160.001
            files.append({'file':name,**item})
    assert sorted(p['id'] for f in files for p in f['paths'])==['back','base','front','left','lid','right']
    desk.locator('#stock-width').fill('300')
    desk.locator('#stock-height').fill('200')
    desk.locator('#page').select_option('0')
    desk.locator('#panel').select_option('Front')
    desk.evaluate('window.scrollTo(0,0)')
    desk.screenshot(path=OUT/'stock.png',full_page=True)
    desk.locator('#rotate').uncheck()
    exact_stock=[]
    for kerf in [0.02,0.05,0.21,0.30,0.24]:
        width,height=136+kerf,96+kerf
        desk.locator('#kerf').fill(str(kerf))
        desk.locator('#stock-width').fill(str(width))
        desk.locator('#stock-height').fill(str(height))
        assert desk.locator('#download').is_enabled(), desk.locator('#stock-error').inner_text()
        assert not desk.locator('#stock-error').is_visible()
        exact_stock.append({'kerf':kerf,'width':width,'height':height,'status':desk.locator('#stock-status').inner_text()})
        desk.locator('#stock-width').fill(str(width-.000001))
        assert desk.locator('#download').is_disabled() and desk.locator('#stock-error').is_visible()
        desk.locator('#stock-width').fill(str(width))
    with desk.expect_download() as dl: desk.locator('#download').click()
    exact_zip=Path(temp)/dl.value.suggested_filename
    dl.value.save_as(exact_zip)
    exact_faces=[]
    with ZipFile(exact_zip) as archive, served(temp) as exported:
        assert archive.testzip() is None
        for name in archive.namelist():
            assert Path(name).name==name
            (Path(temp)/name).write_bytes(archive.read(name))
            artifact.goto(exported+'/'+name)
            assert artifact.locator('svg').get_attribute('width')=='136.24mm'
            assert artifact.locator('svg').get_attribute('height')=='96.24mm'
            exact_faces.extend(artifact.locator('path').evaluate_all('(ps)=>ps.map(p=>p.id)'))
    assert sorted(exact_faces)==['back','base','front','left','lid','right']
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
    mobile.locator('#fit').check()
    mobile.locator('#page').select_option('1')
    assert mobile.locator('#stock-status').inner_text()=='2 sheets · all 6 panels fit'
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    mobile.evaluate('window.scrollTo(0,0)')
    mobile.screenshot(path=OUT/'mobile-stock.png',full_page=True)
    assert not errors, errors
    browser.close()
    print(json.dumps({'desktop':'1400x900','mobile':'390x844','errors':errors,'restored':True,'reopened':survey,'precision_fixture':edge_report,'zip_crc_verified':True,'reopened_stock_sheets':files,'exact_stock':exact_stock,'exact_fit_reopened_faces':exact_faces},indent=2))
