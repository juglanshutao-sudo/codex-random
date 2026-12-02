"""Exercise the real static site in Chromium. Run from the project root."""
import argparse
import mimetypes
import hashlib
import json
import os
from urllib.parse import urlsplit
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, default=ROOT / 'evidence')
args=parser.parse_args()
out=args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
url='http://atlas.test/'
def load_site(context):
    def local(route):
        name=urlsplit(route.request.url).path.lstrip('/') or 'index.html'
        path=(ROOT/name).resolve()
        if ROOT not in path.parents or not path.is_file():
            route.fulfill(status=404,body='')
            return
        mime='text/javascript' if path.suffix=='.mjs' else mimetypes.guess_type(name)[0]
        route.fulfill(status=200,content_type=mime or 'application/octet-stream',body=path.read_bytes())
    context.route(url+'**',local)
log=[]
def check(name, result):
    assert result, name
    log.append(name)
def save(page, selector, name):
    with page.expect_download() as ev:
        page.locator(selector).click()
    target=out/name
    ev.value.save_as(target)
    return target
def capture(page,name):
    page.screenshot(path=out/name, animations='disabled',full_page=True)
def open_file(page,path):
    page.locator('#file').set_input_files(path)
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Opened ')")
def stop_toast(page):
    page.wait_for_function("document.querySelector('#status').textContent === ''",timeout=6500)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1440,'height':940},device_scale_factor=1,accept_downloads=True,reduced_motion='reduce')
    errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    load_site(page.context)
    page.goto(url,wait_until='networkidle')
    check('initial original proof',page.locator('#title').inner_text()=='Echo lattice')
    capture(page,'desktop.png')
    save(page,'#export','echo-lattice.svg')
    page.locator('#edit').click()
    bit=page.get_by_role('button',name='Generation -1 cell 0',exact=True)
    before=bit.get_attribute('aria-pressed');bit.click()
    check('previous seed editable',bit.get_attribute('aria-pressed')!=before)
    bit=page.get_by_role('button',name='Generation 0 cell 2',exact=True)
    before=bit.get_attribute('aria-pressed');bit.click()
    check('current seed editable',bit.get_attribute('aria-pressed')!=before)
    page.get_by_role('button',name='Next seed cells').click()
    check('seed cell paging',page.locator('.pager output').inner_text().startswith('Cells 8'))
    page.locator('#close').click()
    page.get_by_role('button',name='Output for 111').click()
    check('rule output table',page.locator('#rule').input_value()=='254')
    page.locator('#rule').fill('150');page.locator('#rule').press('Tab')
    page.locator('#forward').click();page.locator('#back').click()
    check('step both directions',page.locator('#time').inner_text()=='0')
    page.locator('#play').click()
    page.wait_for_function("Number(document.querySelector('#time').textContent)>0")
    page.locator('#play').click()
    page.locator('#reverse').click()
    page.wait_for_function("Number(document.querySelector('#time').textContent)<0")
    page.locator('#reverse').click();page.locator('#origin').click()
    page.locator('#canvas').focus();page.locator('#canvas').press('ArrowUp')
    check('keyboard probe',page.locator('#probeTime').input_value()=='-1')
    page.locator('#probeTime').fill('-7');page.locator('#probeTime').press('Tab')
    page.locator('#cell').fill('36');page.locator('#cell').press('Tab')
    page.locator('#fork').click()
    check('nonzero-time fork with difference print',page.locator('#compare').input_value()=='difference' and page.locator('#time').inner_text()=='-7')
    page.locator('#compare').select_option('source')
    source=page.locator('#canvas').evaluate('c=>c.toDataURL()')
    page.locator('#compare').select_option('plate')
    check('source and fork render different pixels',source!=page.locator('#canvas').evaluate('c=>c.toDataURL()'))
    page.locator('#compare').select_option('difference')
    page.get_by_role('button',name='Pine / ochre').click()
    page.locator('#radius').select_option('36')
    stop_toast(page);capture(page,'fork-desktop.png')
    saved=save(page,'#save','example-atlas.json')
    svg=save(page,'#export','fork-difference.svg')
    endpoint=save(page,'#pair','endpoint.json')
    first=svg.read_bytes();data=json.loads(saved.read_text())
    check('portable file includes both plates and frozen source',len(data['plates'])==2 and data['plates'][1]['source']=={'plate':0,'cell':36,'time':-7})
    check('endpoint file includes only isolated state',set(json.loads(endpoint.read_text()))=={'format','version','pair','rule','anchor'})
    page.reload();open_file(page,saved)
    check('reopen displayed branch',page.locator('#title').inner_text()=='Fork 01' and page.locator('#compare').input_value()=='difference')
    with page.expect_download() as d:
        page.locator('#export').click()
    check('reopened SVG byte-identical',d.value.path().read_bytes()==first)
    bad={'name':'bad.json','mimeType':'application/json','buffer':b'{"version":1,"format":"reverse-rule-pair","pair":["x","0"]}'}
    page.locator('#file').set_input_files(bad)
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Could not open')")
    check('bad file retains current branch',page.locator('#title').inner_text()=='Fork 01')
    page.reload();open_file(page,endpoint)
    check('isolated endpoint opens at negative time',page.locator('#title').inner_text()=='Recovered pair' and page.locator('#time').inner_text()=='-7')
    page.locator('#collection').click()
    page.get_by_label('Study',exact=True).select_option('1');page.get_by_label('Width').select_option('31')
    page.get_by_role('button',name='Add plate').click()
    check('distinct study with selected width',page.locator('#title').inner_text()=='Oblique drift' and page.locator('#dimensions').text_content().startswith('31 cells'))
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mobile.on('pageerror',lambda err:errors.append(str(err)))
    load_site(mobile.context)
    mobile.goto(url,wait_until='networkidle')
    check('mobile page has no horizontal overflow',mobile.evaluate('document.documentElement.scrollWidth===innerWidth'))
    capture(mobile,'mobile.png')
    mobile.locator('#canvas').tap(position={'x':37,'y':24});mobile.locator('#fork').tap()
    check('mobile touch branch',mobile.locator('#compare').input_value()=='difference')
    mobile.locator('#edit').tap();mobile.get_by_role('button',name='Previous seed cells').wait_for()
    check('mobile modal fits screen',mobile.locator('#dialog').bounding_box()['width']<=390)
    mobile.locator('#close').tap()
    mobile.locator('#recover').tap()
    check('recovery works on a touch viewport',mobile.locator('#recoveryTime').is_visible() and mobile.locator('#dialog').bounding_box()['width']<=390)
    mobile.locator('#close').tap()
    archive=browser.new_page(accept_downloads=True);load_site(archive.context);archive.goto(url)
    def goto_time(q,v):
        q.locator('#probeTime').fill(str(v));q.locator('#probeTime').press('Tab')
    goto_time(archive,-17);target=save(archive,'#pair','witness-target.json')
    goto_time(archive,84);end=save(archive,'#pair','witness-endpoint.json');archive.close()
    cold=browser.new_page(viewport={'width':1280,'height':900},accept_downloads=True)
    load_site(cold.context);cold.goto(url);cold.on('pageerror',lambda err:errors.append(str(err)))
    open_file(cold,end);cold.locator('#recover').click()
    cold.locator('#recoveryTime').fill('-17')
    expected=json.loads(target.read_text())
    recovered=lambda:[c.text_content().replace(' ','') for c in cold.locator('.recoveryrow code').all()]
    check('fresh endpoint reconstructs both original rows across 101 backward steps before reference input',recovered()==expected['pair'])
    cold.locator('#compareFile').set_input_files(target)
    cold.wait_for_function("document.querySelector('#recoveryVerdict')?.textContent.startsWith('Every bit')")
    witness=save(cold,'#saveWitness','recovery-witness.json')
    receipt=json.loads(witness.read_text())
    check('downloaded witness records independent input and exact comparison',receipt['target']==expected and receipt['endpoint']==json.loads(end.read_text()) and receipt['result']['matched'] and receipt['result']['steps']==-101)
    stop_toast(cold);capture(cold,'recovery-desktop.png')
    def upload_reference(obj):
        cold.locator('#compareFile').set_input_files({'name':'reference.json','mimeType':'application/json','buffer':json.dumps(obj).encode()})
    altered=json.loads(target.read_text());r=altered['pair'][0];altered['pair'][0]=('1' if r[0]=='0' else '0')+r[1:]
    upload_reference(altered);cold.wait_for_function("document.querySelector('#recoveryVerdict')?.textContent.includes('mismatched')")
    check('one corrupted bit yields its column and a truthful mismatch witness',cold.locator('.recoveryrow mark').count()==1 and 'cells 0' in cold.locator('.recoveryrow').first.inner_text() and not json.loads(save(cold,'#saveWitness','mismatch-witness.json').read_text())['result']['matched'])
    altered['rule']=0;upload_reference(altered);cold.locator('.recoveryoutput[role=alert]').wait_for()
    check('incompatible rule invalidates comparison and actions',cold.locator('#useRecovered').is_disabled() and cold.locator('#saveWitness').is_disabled())
    cold.locator('#compareFile').set_input_files(target);cold.locator('#useRecovered').click()
    check('promoted reconstruction exports the exact independent target file',json.loads(save(cold,'#pair','recovered-target.json').read_text())==expected)
    check('no JavaScript page errors',not errors)
    report={'browser':browser.version,'desktop':[1440,940],'mobile':[390,844],'checks':log,'reopenedSVGsha256':hashlib.sha256(first).hexdigest(),'pageErrors':errors}
    (out/'browser.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    browser.close()

