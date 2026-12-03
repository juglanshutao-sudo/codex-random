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
    page.screenshot(path=out/'desktop-v3.png')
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
    page.screenshot(path=out/'filtered-v3.png',full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    page.evaluate('window.scrollTo(0,0)')
    page.screenshot(path=out/'narrow-v3.png',full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    assert abs(page.locator('.plot').bounding_box()['width']-page.locator('.obs').bounding_box()['width'])<2
    page.click('#chooseD');page.click('#apply');assert '2 / 2' in page.locator('#filter').inner_text()
    # Import the independent reviewer's decimal tangent, both adjacent
    # representable angles, and their A/B-swapped equivalents.
    report['v2_tangent']=[]
    page.set_viewport_size({'width':1440,'height':1000})
    base=json.loads((examples/'worked-observation.json').read_text())
    for h,n in ((.15999999999999998,2),(.16,1),(.16000000000000003,0)):
        for swap in (False,True):
            pair=[dict(lat=.01,lon=23,h=.15),dict(lat=.02,lon=23,h=h)]
            if swap: pair.reverse()
            scenario=dict(base,a=pair[0],b=pair[1],preset='custom',applied=False)
            source=Path(tmp)/'review.json';source.write_text(json.dumps(scenario))
            page.locator('#file').set_input_files(source)
            page.wait_for_function('([a,b])=>state.a.h===a && state.b.h===b',arg=[pair[0]['h'],pair[1]['h']])
            assert page.locator('.candidate').count()==n
            if n==2:
                positions=page.locator('.candidate .number').all_inner_texts()
                assert len(set(positions))==2
                boxes=page.locator('#sky [data-marker]').evaluate_all('(nodes)=>nodes.map(n=>{const r=n.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]})')
                for i,(l,t,r,b) in enumerate(boxes):
                    assert all(min(r,x[2])<=max(l,x[0]) or min(b,x[3])<=max(t,x[1]) for x in boxes[:i])
            if n==1:
                assert '89.86°N' in page.locator('.candidate').inner_text()
                assert '23.00°E' in page.locator('.candidate').inner_text()
                if not swap:
                    (examples/'inner-tangent.json').write_text(json.dumps(scenario,indent=2)+'\n')
            with page.expect_download() as dl: page.click('#exportCsv')
            dest=examples/'inner-tangent-residuals.csv' if n==1 and not swap else Path(tmp)/'probe.csv'
            dl.value.save_as(dest)
            with dest.open(encoding='utf-8-sig') as f: probe=list(csv.DictReader(f))
            assert len(probe)==3*n
            residuals=[float(r['residual_pred_minus_obs_deg']) for r in probe if r['star'] in ('A','B')]
            assert all(abs(v)<1e-10 for v in residuals)
            report['v2_tangent'].append({'b_h':h,'swapped':swap,'state':page.locator('#geoStatus').inner_text(),'csv_rows':len(probe),'AB_residuals':residuals})
    page.select_option('#preset','standard')
    assert '可保证区分' in page.locator('#planVerdict').inner_text()
    page.click('#chooseE')
    assert '端点 45°' in page.locator('#planVerdict').inner_text()
    page.click('#tryShared');assert '2 / 2' in page.locator('#filter').inner_text()
    page.fill('#tolerance','0.5')
    assert '待检验' in page.locator('#filter').inner_text()
    assert '相隔 1°' in page.locator('#planVerdict').inner_text() and page.locator('#tryShared').is_hidden()
    page.fill('#tolerance','2')
    assert '44° ～ 46°' in page.locator('#planVerdict').inner_text()
    page.click('#tryShared');assert '2 / 2' in page.locator('#filter').inner_text()
    assert 'C 可保证区分' in page.locator('#advice').inner_text()
    page.evaluate('window.scrollTo(0,0)')
    page.screenshot(path=out/'overlap-v3.png',full_page=True)
    for button,name in [('save','shared-reading.json'),('exportCsv','shared-reading.csv')]:
        with page.expect_download() as dl: page.click('#'+button)
        dl.value.save_as(examples/name)
    with (examples/'shared-reading.csv').open(encoding='utf-8-sig') as f:
        planned=[r for r in csv.DictReader(f) if r['star']=='E']
    assert len(planned)==2 and all(r['third_inside']=='true' and r['two_site_band_relation']=='overlap' for r in planned)
    assert abs(float(planned[0]['possible_reading_min_deg'])-44)<1e-9
    page.click('#chooseC');page.fill('#tolerance','30')
    assert '三颗星均可能' in page.locator('#advice').inner_text() and '端点 45°' in page.locator('#planVerdict').inner_text()
    page.locator('#file').set_input_files(examples/'shared-reading.json')
    page.wait_for_function("state.choice==='E' && state.applied")
    assert '2 / 2' in page.locator('#filter').inner_text()
    page.set_viewport_size({'width':390,'height':844})
    page.locator('#planner').scroll_into_view_if_needed()
    page.locator('.third').screenshot(path=out/'plan-mobile-v3.png')
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    report['v3_planning']={'E_half_degree':'disjoint by 1 degree','E_one_degree':'shared 45 degree endpoint','E_two_degrees':'overlap [44,46], shared 45 accepts both','C_at_30':'endpoint, no guaranteed cards','reopened_choice':'E, 45, +/-2','exported_third_rows':planned}
    assert not errors, errors
    report.update({'chromium':browser.version,'desktop':'1440×1000','mobile':'390×844','csv_rows':len(rows),'saved_version':json.loads((examples/'worked-observation.json').read_text())['version'],'console_errors':errors,'recovery':'invalid JSON schema and out-of-range latitude retained valid state','view':'real drag, arrow key and reset','mobile_flow':'changed third star and filtered both'})
    browser.close()
print(json.dumps(report,ensure_ascii=False,indent=2))
