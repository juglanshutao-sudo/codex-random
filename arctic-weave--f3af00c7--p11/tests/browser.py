"""Run against a local static server. Save screenshots, proof, and reproducible session."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
base=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:43111'
def marks(page):
    return page.locator('#art rect[data-id]').count()
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':960},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(base+'/index.html')
    art=page.locator('#art')
    initial=art.inner_html()
    assert marks(page)==18*19
    page.screenshot(path=root/'evidence/desktop.png',full_page=True)
    page.locator('#back').click();assert marks(page)==17*18
    page.locator('#forward').click();assert art.inner_html()==initial
    page.get_by_role('button',name='1 消碰').click()
    cut=art.inner_html(); cut_count=marks(page)
    page.get_by_role('button',name='2 滑移').click()
    assert cut!=art.inner_html() and cut_count==marks(page)<342
    page.get_by_role('button',name='3 填充').click()
    page.locator('#palette').select_option('lichen');assert initial!=art.inner_html()
    before=art.inner_html();page.locator('#color').select_option('age');assert before!=art.inner_html()
    page.locator('#swatches button').nth(2).click();assert 0<marks(page)<342
    page.locator('#seed').fill('   ');page.locator('#apply').click();assert page.locator('#error').inner_text()
    page.locator('#seed').fill('雪原-41');page.locator('#apply').click()
    page.locator('#swatches button').first.click()
    final=art.inner_html();assert final!=initial and marks(page)==342
    session=page.url.split('#')[-1]
    page.reload();assert art.inner_html()==final
    with page.expect_download() as result:page.locator('#export').click()
    dest=root/'examples/snowfield-41.svg';result.value.save_as(dest)
    svg=ET.parse(dest).getroot();assert len(svg.findall('.//*[@data-id]'))==342
    page.goto(base+'/examples/snowfield-41.svg');assert page.locator('svg').count()==1
    mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
    mobile.goto(base+'/index.html');mobile.locator('#forward').tap();assert marks(mobile)==19*20
    mobile.locator('#phases button').nth(1).tap()
    mobile.evaluate('window.scrollTo(0,0)');mobile.screenshot(path=root/'evidence/mobile.png',full_page=True)
    assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
    assert not errors, errors
    (root/'examples/session.json').write_text(json.dumps({'fragment':session,'order':18,'tiles':342,'seed':'雪原-41','palette':'lichen','color':'age','layer':'all','phase':'fill'},ensure_ascii=False,indent=2)+'\n')
    print('desktop 1440x960; mobile 390x844; 18→17→18 exact; phase, color, layer, seed, recovery, reload, standalone SVG parse/open passed')
    mobile.locator('#trace').tap()
    assert mobile.locator('#counter').inner_text()=='04'
    mobile.locator('#toProof').tap()
    assert mobile.locator('.proof').evaluate('(e)=>e===document.activeElement')
    mobile.screenshot(path=root/'evidence/mobile-trace.png',full_page=True)
    mobile.locator('#toControls').tap()
    assert mobile.locator('#order').evaluate('(e)=>e===document.activeElement')
    trace=mobile.locator('#witness').inner_text()
    tile_id=trace.split('（')[0].split(' ')[1]
    def tracked():
        return mobile.locator(f'#art rect[data-id="{tile_id}"]').evaluate('(e)=>[+e.getAttribute("x"),+e.getAttribute("y"),e.dataset.dir]')
    moved=tracked()
    mobile.locator('#phases button').first.tap()
    old=tracked()
    directions={'N':(0,-1),'S':(0,1),'W':(-1,0),'E':(1,0)}
    assert old[2] == moved[2]
    assert (moved[0]-old[0],moved[1]-old[1]) == directions[old[2]]
    outlines=mobile.locator('#motion g g').last.locator('rect').evaluate_all('(es)=>es.map(e=>[+e.getAttribute("x"),+e.getAttribute("y")])')
    assert outlines==[old[:2],moved[:2]], outlines
    trace_url=mobile.url
    mobile.reload();assert mobile.locator('#witness').inner_text()==trace
    page.goto(trace_url)
    page.wait_for_selector('#motion rect',state='attached')
    plate=page.locator('#art').inner_html()
    page.locator('#trace').click()
    assert not page.locator('#motion rect').count() and plate==page.locator('#art').inner_html()
    print('Order 4 witness',tile_id,old,'→',moved,'matches both outlines; mobile jumps, trace replay and clean ink output passed')
    browser.close()
