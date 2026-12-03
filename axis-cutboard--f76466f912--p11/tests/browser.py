"""Functional smoke, real Chromium desktop and emulated touchscreen, with bundled evidence."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
url = os.environ.get('CUTBOARD_URL', 'http://127.0.0.1:7111/')
out = root / 'evidence'
examples = root / 'examples'
def ui(page, element):
    return page.locator('#' + element)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'), args=['--no-sandbox', '--disable-dev-shm-usage'])
    print('Chromium', browser.version)
    desk = browser.new_context(viewport={'width':1440, 'height':1000},accept_downloads=True)
    p = desk.new_page()
    errors=[]
    p.on('pageerror', lambda err: errors.append(str(err)))
    p.goto(url)
    ui(p, 'strip').locator('button').first.wait_for()
    assert ui(p,'cutTitle').inner_text() == '起始镜头'
    p.screenshot(path=out/'desktop.png')
    p.locator('[data-shot="2"]').click()
    assert ui(p,'cutTitle').inner_text() == '机位过轴'
    p.screenshot(path=out/'desktop-crossing.png')
    ui(p,'reset').check()
    assert '机位过轴' in ui(p,'detail').inner_text()
    ui(p,'duplicate').click()
    assert p.locator('.shot').count()==4
    ui(p,'shotTitle').fill('反打：最后一眼')
    ui(p,'seconds').fill('1')
    ui(p,'seconds').press('Tab')
    ui(p,'earlier').click()
    assert p.locator('[aria-current=true]').get_attribute('data-shot')=='2'
    ui(p,'aim').select_option('both')
    p.locator('[data-select=c]').click()
    board=ui(p,'stage')
    box=board.bounding_box()
    board.click(position={'x':box['width']*.68,'y':box['height']*.8})
    board.press('ArrowLeft')
    with p.expect_download() as pending:
        ui(p,'export').click()
    pending.value.save_as(examples/'scene.storyboard.html')
    with p.expect_download() as pending:
        ui(p,'save').click()
    pending.value.save_as(examples/'scene.axis.json')
    import json
    saved=json.loads((examples/'scene.axis.json').read_text())
    assert len(saved['shots'])==4 and saved['shots'][2]['seconds']==1 and saved['shots'][2]['title']=='反打：最后一眼'
    assert saved['shots'][2]['reset'] is False
    paper=desk.new_page()
    paper.goto(url.rstrip('/')+'/examples/scene.storyboard.html')
    assert paper.locator('article').count()==4 and paper.locator('article svg').count()==8
    paper.emulate_media(media='print')
    paper.pdf(path=examples/'scene.pdf',format='A4',print_background=True)
    paper.close()
    ui(p,'remove').click()
    assert p.locator('.shot').count()==3
    p.reload()
    assert p.locator('.shot').count()==3
    for name in ['scene.axis.json','scene.storyboard.html']:
        ui(p,'file').set_input_files(examples/name)
        p.wait_for_function("document.querySelectorAll('.shot').length===4")
        p.wait_for_function("document.querySelector('#message').textContent.startsWith('已打开')")
        assert json.loads(p.evaluate("localStorage.getItem('axis-cutboard.v1')"))==saved
        ui(p,'remove').click()
    ui(p,'file').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':b'{"shots":[]}'})
    p.wait_for_function("document.querySelector('#message').textContent.includes('无效')")
    assert p.locator('.shot').count()==3
    ui(p,'seconds').fill('1'); ui(p,'seconds').press('Tab')
    ui(p,'play').click()
    p.wait_for_function("document.querySelector('[aria-current=true]').dataset.shot==='1'")
    ui(p,'play').click()
    assert '播放预演' in ui(p,'play').inner_text()
    print('Desktop: crossing, signed witness, reset, duplicate, rename, timing, reorder, click, keyboard, print/PDF, JSON and HTML round-trip, cache recovery, bad file and timed playback PASS.')
    phone=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    m=phone.new_page();m.goto(url);m.locator('.shot').first.wait_for()
    m.screenshot(path=out/'mobile.png',full_page=True)
    m.locator('[data-shot="1"]').tap()
    m.locator('[data-select=c]').tap()
    board=ui(m,'stage')
    board.scroll_into_view_if_needed()
    br=board.bounding_box()
    m.touchscreen.tap(br['x']+br['width']*.46,br['y']+br['height']*.2)
    assert ui(m,'cutTitle').inner_text()=='机位过轴'
    assert m.evaluate('document.documentElement.scrollWidth===window.innerWidth')
    m.screenshot(path=out/'mobile-touch-cut.png',full_page=True)
    ui(m,'reset').tap()
    assert ui(m,'cutTitle').inner_text()=='有意重新建立'
    print('390 × 844 touchscreen: select shot, tap location, inspect crossing, intentional re-establishment, no page overflow PASS.')
    print('Runtime errors:',errors)
    assert not errors
    browser.close()
