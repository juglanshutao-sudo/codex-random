"""Both tied corrections, prefix conflict and corrected exercise re-open, via the learner UI."""
import json, shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'evidence'
def open_sample(p):
    p.locator('#library').click();p.locator('[data-sample=conflicting]').click()
def import_case(p,obj):
    p.locator('#file').set_input_files({'name':'work.json','mimeType':'application/json','buffer':json.dumps(obj,ensure_ascii=False).encode()})
    p.wait_for_function("document.querySelector('#status').textContent.includes('已导入')")
with ThreadingHTTPServer(('127.0.0.1',48109),partial(SimpleHTTPRequestHandler,directory=ROOT)) as server,sync_playwright() as driver:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=driver.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    p=browser.new_page(viewport={'width':1380,'height':1010})
    errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto('http://127.0.0.1:48109/',wait_until='load')
    open_sample(p);p.locator('#reviewConflicts').click()
    assert p.locator('.conflict-group').count()==2
    p.screenshot(path=out/'v3-conflicts-desktop.png')
    p.locator('[data-observation="5/direction/1"]').click()
    assert p.locator('.lane-map .active').all_text_contents()==['2','3']
    assert p.locator('#observedAgain').input_value()=='无交叉'
    p.locator('#applyAgain').click()
    assert '无法解释' in p.locator('#resultTitle').inner_text()
    p.locator('#reviewConflicts').click();p.locator('[data-observation="5/direction/1"]').click()
    p.locator('#observedAgain').select_option('左压右');p.locator('#applyAgain').click()
    assert p.locator('#candidates [data-history="1"]').count()==1
    with p.expect_download() as d:p.locator('#download').click()
    f=out/'rechecked-case.json';d.value.save_as(f)
    changed=json.loads(f.read_text())
    assert len(changed['observations'])==6
    open_sample(p)
    import_case(p,changed)
    assert p.locator('#candidates [data-history="1"]').count()==1
    p.locator('#inspectOnly').click()
    p.pdf(path=out/'rechecked-card.pdf',format='A4',print_background=True,prefer_css_page_size=True)
    open_sample(p);p.set_viewport_size({'width':390,'height':844})
    p.locator('#reviewConflicts').click()
    p.locator('[data-observation="1/id/2"]').click()
    assert p.locator('.lane-map .active').all_text_contents()==['2']
    p.screenshot(path=out/'v3-recheck-mobile.png')
    p.locator('#observedAgain').select_option('C');p.locator('#applyAgain').click()
    assert p.locator('#candidates [data-history="5"]').count()==1
    p.locator('#candidates [data-history="5"]').click()
    assert p.locator('#chartTitle').is_visible()
    assert 0<=p.locator('#chartTitle').bounding_box()['y']<150
    anchor=json.loads((ROOT/'examples/double.json').read_text())
    anchor['confirmed']=2
    anchor['observations'].append({'step':1,'mode':'id','slot':2,'value':'B'})
    import_case(p,anchor)
    p.locator('#reviewConflicts').click();p.locator('[data-prefix]').click()
    p.locator('#confirmed').select_option('0');p.locator('#apply').click()
    assert p.locator('#candidates [data-history="1"]').count()==1
    assert not errors,errors
    print(json.dumps({'sumOfObservedClaims':6,'minimumRechecks':1,'tiedSets':2,'unchangedRecheck':'still inconsistent','directionRecheck':'left-over-right → skip 1','numberRecheck':'C → skip 5','confirmedPrefix':'reset after physical review → skip 1','exportReopen':'6 claims, skip 1','errors':errors,'result':'PASS'},indent=2))
    browser.close()
