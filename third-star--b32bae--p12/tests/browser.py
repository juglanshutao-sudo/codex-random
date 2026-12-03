"""Exercise the shipped static page in Chromium. Run from the project directory."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from threading import Thread
from tempfile import TemporaryDirectory
import csv, json, os, shutil, xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = root / 'evidence'
examples = root / 'examples'
report = {}
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

with ThreadingHTTPServer(('127.0.0.1',48112),partial(QuietHandler,directory=str(root))) as server, sync_playwright() as pw, TemporaryDirectory() as tmp:
    Thread(target=server.serve_forever,daemon=True).start()
    browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1440,'height':1000}, device_scale_factor=1)
    errors = []
    page.on('pageerror',lambda err: errors.append(str(err)))
    page.goto('http://127.0.0.1:48112/index.html')
    page.locator('.candidate').first.wait_for()
    assert page.locator('.candidate').count()==2
    page.screenshot(path=out/'desktop.png')
    assert '75.00°' in page.locator('.candidate').first.inner_text() and '15.00°' in page.locator('.candidate').last.inner_text()
    page.click('#apply')
    assert '1 / 2' in page.locator('#filter').inner_text()
    report['strong_star'] = page.locator('#filter').inner_text()
    for button,name in [('save','worked-observation.json'),('exportCsv','worked-residuals.csv'),('exportSvg','worked-hemispheres.svg')]:
        with page.expect_download() as dl: page.click('#'+button)
        dl.value.save_as(examples/name)
    with (examples/'worked-residuals.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==6 and [r['third_inside'] for r in rows if r['star']=='C']==['true','false']
    svg=ET.parse(examples/'worked-hemispheres.svg').getroot(); assert svg.tag.endswith('svg') and len(svg.findall('.//{*}path'))>100
    page.click('#chooseD'); page.click('#apply'); assert '2 / 2' in page.locator('#filter').inner_text()
    report['equator'] = page.locator('#filter').inner_text()
    page.click('#chooseE'); page.fill('#tolerance','2'); page.click('#apply'); assert '2 / 2' in page.locator('#filter').inner_text()
    page.fill('#observed','88');page.click('#apply');assert '0 / 2' in page.locator('#filter').inner_text()
    report['weak_and_wrong_reading']='E=46°, ±2° retains both; E=88°, ±2° retains neither'
    for preset,n in [('touch',1),('miss',0),('same',0),('opposite',0),('near',0),('date',2)]:
        page.select_option('#preset',preset)
        assert page.locator('.candidate').count()==n
        report[preset] = page.locator('#geoStatus').inner_text()
    assert '180.00°' in page.locator('.candidate').first.inner_text()
    page.locator('#file').set_input_files(examples/'worked-observation.json')
    assert '1 / 2' in page.locator('#filter').inner_text()
    invalid=Path(tmp)/'bad.json';invalid.write_text('{"format":4}')
    page.locator('#file').set_input_files(invalid)
    assert '打开失败' in page.locator('#feedback').inner_text()
    assert '1 / 2' in page.locator('#filter').inner_text()
    page.select_option('#preset','standard')
    slider=page.locator('#aSlide').bounding_box()
    y=slider['y']+slider['height']/2
    page.mouse.move(slider['x']+slider['width']*.67,y);page.mouse.down();page.mouse.move(slider['x']+slider['width']*.71,y,steps=4);page.mouse.up()
    assert float(page.locator('#aOut').inner_text()[:-1])>32
    page.select_option('#preset','standard')
    page.locator('#aSlide').focus();page.keyboard.press('ArrowRight')
    assert page.locator('#aOut').inner_text()=='30.1°'
    page.locator('.sight summary').first.click();page.fill('#alat','12');page.locator('#alat').press('Tab')
    assert '12.0°N' in page.locator('#aSummary').inner_text()
    page.fill('#alat','96');page.locator('#alat').press('Tab');assert page.locator('#alat').input_value()=='12'
    page.select_option('#preset','date')
    label=page.locator('#sky text').all_text_contents()
    box=page.locator('#sky').bounding_box()
    x=box['x']+.28*box['width'];y=box['y']+.45*box['height']
    page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+90,y+16,steps=5);page.mouse.up()
    assert label!=page.locator('#sky text').all_text_contents()
    page.locator('#sky').focus(); page.keyboard.press('ArrowUp')
    page.click('#home');assert label==page.locator('#sky text').all_text_contents()
    page.locator('.sight summary').first.click()
    page.select_option('#preset','standard')
    page.click('#apply')
    page.locator('#candidates').scroll_into_view_if_needed()
    page.screenshot(path=out/'filtered.png',full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    page.evaluate('window.scrollTo(0,0)')
    page.screenshot(path=out/'narrow.png',full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    assert abs(page.locator('.plot').bounding_box()['width']-page.locator('.obs').bounding_box()['width'])<2
    page.click('#chooseD');page.click('#apply');assert '2 / 2' in page.locator('#filter').inner_text()
    assert not errors, errors
    report.update({'chromium':browser.version,'desktop':'1440×1000','mobile':'390×844','csv_rows':len(rows),'saved_version':json.loads((examples/'worked-observation.json').read_text())['version'],'console_errors':errors,'recovery':'invalid JSON schema and out-of-range latitude retained valid state','view':'real drag, arrow key and reset','mobile_flow':'changed third star and filtered both'})
    browser.close()
print(json.dumps(report,ensure_ascii=False,indent=2))
