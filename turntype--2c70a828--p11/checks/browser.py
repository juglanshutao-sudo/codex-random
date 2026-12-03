"""Exercise the standalone editor with Chromium. Requires Python Playwright."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import sys
import threading
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = Path(os.environ.get('TURNTYPE_EVIDENCE', ROOT / 'evidence'))
EVIDENCE.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT))
from run import server
NS = '{http://www.w3.org/2000/svg}'


def state(page):
    return page.evaluate("JSON.parse(localStorage.getItem('turntype.draft.v1'))")


def dot(page, x, y, touch=False):
    box = page.locator('#board').bounding_box()
    pos = (box['x'] + (x + .5)*box['width']/7, box['y'] + (y + .5)*box['height']/9)
    if touch:
        page.touchscreen.tap(*pos)
    else:
        page.mouse.click(*pos)


def download(page, selector, dest):
    with page.expect_download() as event:
        page.locator(selector).click()
    event.value.save_as(dest)


def xml_dots(path):
    svg = ET.parse(path).getroot()
    width, height = map(int,svg.attrib['viewBox'].split()[2:])
    ink = svg.find(f"{NS}g[@id='ink']")
    return {(int(r.attrib['x']),int(r.attrib['y'])) for r in ink}, width, height


def workflow(browser,tmp,url):
    page = browser.new_page(viewport={'width':1366,'height':900})
    errors=[]
    page.on('pageerror',lambda err: errors.append(str(err)))
    page.goto(url)
    page.locator('#pairs button').nth(1).click()
    original = state(page)['project']
    page.locator('#erase').click()
    dot(page,1,1)
    changed = state(page)['project']
    assert changed['grids'][1][1][1]=='0' and original['grids'][1][1][1]=='1'
    page.locator('#flip').click()
    assert state(page)['selected']==1 and state(page)['turned']
    page.locator('#undo').click()
    assert state(page)['project']==original
    page.locator('#redo').click()
    assert state(page)['project']==changed
    if not state(page)['turned']:
        page.locator('#flip').click()
    page.locator('#pairs button').first.click()
    page.locator('#paint').click()
    dot(page,3,0)
    reversed_change=state(page)['project']
    assert reversed_change['grids'][2][8][3]=='1'
    page.locator('#undo').click()
    assert state(page)['project']==changed
    page.locator('#redo').click()
    assert state(page)['project']==reversed_change
    download(page,'#export',tmp/'reverse.svg')
    page.locator('#flip').click()
    download(page,'#export',tmp/'front.svg')
    f,w,h=xml_dots(tmp/'front.svg')
    r,w2,h2=xml_dots(tmp/'reverse.svg')
    assert (w,h)==(w2,h2)
    assert {(w-1-x,h-1-y) for x,y in f}==r
    expected={(6+i*9+x,5+y) for i,rows in enumerate(reversed_change['grids'])
              for y,row in enumerate(rows) for x,v in enumerate(row) if v=='1'}
    assert f==expected
    for name in ['front.svg','reverse.svg']:
        shutil.copyfile(tmp/name,EVIDENCE/('edited-'+name))
    download(page,'#save',tmp/'edited.json')
    assert json.loads((tmp/'edited.json').read_text())==reversed_change
    shutil.copyfile(tmp/'edited.json',EVIDENCE/'edited.turntype.json')
    page.locator('#new').click()
    page.locator('#front').fill('ink')
    page.locator('#back').fill('penx')
    page.locator('#creator button[type=submit]').click()
    assert '相同' in page.locator('#formError').inner_text()
    page.locator('#back').fill('pen')
    page.locator('#creator button[type=submit]').click()
    assert state(page)['project']['front']=='INK'
    page.locator('#file').set_input_files(tmp/'edited.json')
    page.wait_for_function("document.querySelector('#status').textContent.includes('已打开工程')")
    assert state(page)['project']==reversed_change
    page.reload()
    assert state(page)['project']==reversed_change
    assert 'MOM' in page.locator('#sheet').inner_html()
    (tmp/'broken.json').write_text('{"format":"turntype","version":1}')
    page.locator('#file').set_input_files(tmp/'broken.json')
    page.wait_for_function("document.querySelector('#status').textContent.includes('打开失败')")
    assert state(page)['project']==reversed_change
    page.locator('#file').set_input_files(ROOT/'examples/mom-wow.turntype.json')
    page.wait_for_function("document.querySelector('#status').textContent.includes('已打开工程')")
    page.locator('#pairs button').first.click()
    page.screenshot(path=EVIDENCE/'desktop.png',full_page=True)
    page.close()
    mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True)
    mobile.goto(url)
    mobile.locator('#flip').tap()
    mobile.locator('#pairs button').nth(1).tap()
    mobile.locator('#erase').tap()
    mobile.locator('#board').scroll_into_view_if_needed()
    dot(mobile,1,1,touch=True)
    assert state(mobile)['project']['grids'][1][7][5]=='0'
    mobile.locator('#undo').tap()
    mobile.locator('#overlay').check()
    assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
    mobile.evaluate('scrollTo(0,0)')
    mobile.wait_for_timeout(550)
    bed=mobile.locator('.bed').bounding_box(); foot=mobile.locator('.bed-bottom').bounding_box()
    assert foot['y']+foot['height']<=bed['y']+bed['height']
    mobile.screenshot(path=EVIDENCE/'mobile.png',full_page=True)
    mobile.locator('#board').scroll_into_view_if_needed()
    mobile.screenshot(path=EVIDENCE/'mobile-editor.png')
    mobile.close()
    assert errors==[]
    return {'front_ink_cells':len(f),'rotated_ink_cells':len(r),'rotation_differences':0,
            'svg_width_units':w,'svg_height_units':h,'mobile_width':390,'horizontal_overflow':False,
            'checked':['dual-side edits','reverse/forward history','SVG all cells','JSON download and reopen','reload draft',
                       'invalid JSON preserves artwork','invalid word lengths','touch editing','guide overlay'],'page_errors':errors}


if __name__=='__main__':
    with sync_playwright() as pw, TemporaryDirectory(prefix='turntype-check-') as td, server(0) as http:
        threading.Thread(target=http.serve_forever,daemon=True).start()
        executable=os.environ.get('CHROMIUM') or shutil.which('chromium')
        browser=pw.chromium.launch(executable_path=executable,headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
        result=workflow(browser,Path(td),f'http://127.0.0.1:{http.server_port}/');result['browser']=browser.version;browser.close()
    print(json.dumps(result,ensure_ascii=False,indent=2))
