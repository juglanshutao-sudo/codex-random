"""Real Chromium input, portable files and print verification. Pass an output directory."""
import argparse
import json
from pathlib import Path
import shutil
import threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
out = parser.parse_args().output.resolve()
out.mkdir(exist_ok=True, parents=True)
checks = []
class Assets(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(root),**kwargs)
    def translate_path(self,path):
        if path in ('/proof/rehearsed.html', '/proof/return-route.html'):
            return str(out / Path(path).name)
        return super().translate_path(path)
    def log_message(self, format, *args):
        pass

server=ThreadingHTTPServer(('127.0.0.1',0),Assets)
threading.Thread(target=server.serve_forever,daemon=True).start()
origin='http://127.0.0.1:'+str(server.server_port)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1365, 'height': 925}, accept_downloads=True)
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.goto(origin+'/index.html')
    expect(page.locator('#count')).to_have_text('1 处重叠')
    page.screenshot(path=out / 'desktop.png', full_page=True)
    page.locator('.warning').click()
    expect(page.locator('#clock')).to_have_text('4 s')
    page.locator('#play').click()
    page.wait_for_timeout(150)
    page.get_by_role('button', name='暂停走位').click()
    assert float(page.locator('#clock').inner_text().split()[0]) > 4
    checks.append('initial geometry, warning seek and timed playback')
    page.locator('#cueList').get_by_role('button',name='B 旅客 船还没有走。').click()
    page.locator('#markTime').fill('16')
    page.locator('#cue').fill('雾散之后，再渡。')
    page.locator('#apply').click()
    expect(page.locator('#count')).to_have_text('0 处重叠')
    checks.append('staggered arrival resolves crossing')
    page.locator('#addActor').click()
    page.locator('#name').fill('拾票员')
    page.locator('#actorX').fill('3')
    page.locator('#actorY').fill('6.5')
    page.locator('#firstTime').fill('0')
    page.locator('#apply').click()
    page.locator('#addMark').click()
    page.locator('#who').select_option('3')
    page.locator('#markTime').fill('7')
    page.locator('#markX').fill('3.8')
    page.locator('#markY').fill('6.5')
    page.locator('#cue').fill('拾起车票。')
    page.locator('#apply').click()
    expect(page.locator('#clock')).to_have_text('7 s')
    marker = page.locator('#board [data-actor="3"] circle').first.bounding_box()
    px, py = marker['x']+marker['width']/2, marker['y']+marker['height']/2
    page.mouse.move(px, py)
    page.mouse.down()
    page.mouse.move(px-26, py-3, steps=5)
    page.mouse.up()
    expect(page.locator('#status')).to_contain_text('已移动 拾票员')
    page.locator('#addSet').click()
    page.locator('#name').fill('行李箱')
    page.locator('#setX').fill('2.9')
    page.locator('#setY').fill('6.2')
    page.locator('#setW').fill('0.6')
    page.locator('#setH').fill('0.5')
    page.locator('#apply').click()
    expect(page.locator('#warnings')).to_contain_text('拾票员 × 行李箱')
    page.locator('#sets .entry').last.click()
    page.locator('#setX').fill('10.5')
    page.locator('#apply').click()
    expect(page.locator('#count')).to_have_text('0 处重叠')
    checks.append('actor / cue created, on-map drag, scenery conflict and correction')
    page.locator('#addActor').click()
    page.locator('#name').fill('旅客')
    page.locator('#apply').click()
    expect(page.locator('#error')).to_contain_text('重名')
    page.locator('#cancel').click()
    page.reload()
    expect(page.locator('#cueList')).to_contain_text('雾散之后，再渡。')
    with page.expect_download() as saved:
        page.locator('#save').click()
    saved.value.save_as(out / 'rehearsed.json')
    data=json.loads((out/'rehearsed.json').read_text())
    assert data['scenes'][0]['actors'][3]['marks'][-1]['x'] != 3.8
    page.locator('#file').set_input_files(str(root/'examples'/'last-ferry.json'))
    expect(page.locator('#count')).to_have_text('1 处重叠')
    bad=json.loads((root/'examples'/'last-ferry.json').read_text())
    bad['scenes'][0]['actors'][0]['marks'][1]['t']=0
    page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':json.dumps(bad).encode()})
    expect(page.locator('#status')).to_contain_text('严格递增')
    expect(page.locator('#count')).to_have_text('1 处重叠')
    page.locator('#file').set_input_files(str(out/'rehearsed.json'))
    expect(page.locator('#count')).to_have_text('0 处重叠')
    checks.append('duplicate name rejected, autosave reload, portable JSON roundtrip, invalid import preserves current book')
    page.locator('#newScene').click()
    page.locator('#name').fill('栈桥')
    page.locator('#apply').click()
    expect(page.locator('#sceneTitle')).to_have_text('栈桥')
    page.locator('#undo').click()
    expect(page.locator('#scenePicker option')).to_have_count(1)
    checks.append('new scene and one-step undo')
    with page.expect_download() as printable:
        page.locator('#export').click()
    printable.value.save_as(out/'rehearsed.html')
    page.goto(origin+'/proof/rehearsed.html')
    expect(page.locator('section')).to_have_count(5)
    expect(page.locator('body')).to_contain_text('雾散之后，再渡。')
    expect(page.locator('body')).to_contain_text('拾起车票。')
    page.pdf(path=out/'rehearsed.pdf', prefer_css_page_size=True, print_background=True)
    checks.append('standalone HTML folio and A4 browser PDF')
    # A repeated location and a sheet transition need a shared stage number.
    return_book=json.loads((root/'examples'/'last-ferry.json').read_text())
    marks=[{'x':x,'y':y,'t':2*i,'cue':f'第{i+1}点：'+cue}
           for i,(x,y,cue) in enumerate([(2,2,'首次入场'),(4,2,'停一下'),(2,2,'回望'),
                                         (6,4,'交信'),(2,2,'取票'),(6,4,'回到交信处')])]
    return_book['scenes'][0]['actors']=return_book['scenes'][0]['actors'][:1]
    return_book['scenes'][0]['actors'][0]['marks']=marks
    page.goto(origin+'/index.html')
    expect(page.locator('#cast .entry')).to_have_count(4)
    page.locator('#file').set_input_files({'name':'折返.json','mimeType':'application/json','buffer':json.dumps(return_book,ensure_ascii=False).encode()})
    expect(page.locator('#cast .entry')).to_have_count(1)
    with page.expect_download() as route_sheet:
        page.locator('#export').click()
    route_sheet.value.save_as(out/'return-route.html')
    page.goto(origin+'/proof/return-route.html')
    sheets=page.locator('section')
    expect(sheets).to_have_count(3)
    last=sheets.last
    expect(last.locator('svg')).to_contain_text('4 / 6')
    expect(last.locator('tbody tr')).to_have_count(2)
    expect(last.locator('tbody tr').last).to_contain_text('回到交信处')
    last.screenshot(path=out/'return-route-page.png')
    checks.append('repeated-location numbers 4 / 6, previous point carried onto sheet and two final dialogue rows')
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,device_scale_factor=1,has_touch=True)
    mobile.on('pageerror', lambda err: errors.append(str(err)))
    mobile.goto(origin+'/index.html')
    mobile.locator('.warning').tap()
    expect(mobile.locator('#clock')).to_have_text('4 s')
    assert mobile.evaluate('document.documentElement.scrollWidth === window.innerWidth')
    mobile.wait_for_timeout(450)
    mobile.screenshot(path=out/'mobile.png', full_page=True)
    # Touch the exact shared footprint, independent of which SVG callout is on top.
    center=mobile.locator('#board svg').evaluate("""svg=>{
        const view=svg.getScreenCTM(), p=new DOMPoint(340,194.5).matrixTransform(view);
        return {x:p.x,y:p.y};
    }""")
    for choice in ['A 守灯人','B 旅客']:
        mobile.touchscreen.tap(center['x'],center['y'])
        expect(mobile.locator('#choices button')).to_have_count(2)
        if choice.startswith('A'):
            mobile.screenshot(path=out/'mobile-choose.png')
        mobile.locator('#choices button').filter(has_text=choice.split()[1]).tap()
        expect(mobile.locator('#fields')).to_contain_text(choice.split()[1])
        expect(mobile.locator('#markTime')).to_have_value('4')
        if choice.startswith('B'):
            mobile.locator('#markY').fill('5')
            mobile.locator('#cue').fill('旅客在此刻让行。')
            mobile.locator('#apply').tap()
            expect(mobile.locator('#cueList')).to_contain_text('旅客在此刻让行。')
        else:
            mobile.locator('#cancel').tap()
    checks.append('touch same footprint twice, choose each named actor, insert B mark at 4 s without editing A')
    mobile.locator('#addMark').tap()
    mobile.locator('#markTime').fill('12')
    mobile.locator('#cue').fill('等雾散。')
    mobile.locator('#apply').tap()
    expect(mobile.locator('#cueList')).to_contain_text('等雾散。')
    checks.append('390 px touch warning seek, cue creation and overflow check')
    mobile.locator('#newProject').tap()
    mobile.locator('#title').fill('试排')
    mobile.locator('#name').fill('开场')
    mobile.locator('#apply').tap()
    expect(mobile.locator('#cast .entry')).to_have_count(0)
    expect(mobile.locator('#sceneTitle')).to_have_text('开场')
    mobile.locator('#undo').tap()
    expect(mobile.locator('#cueList')).to_contain_text('等雾散。')
    checks.append('blank book creation and undo restore original')
    assert not errors, errors
    browser.close()
print(json.dumps({'checks':checks,'page_errors':errors},ensure_ascii=False,indent=2))
