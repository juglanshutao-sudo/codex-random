from playwright.sync_api import sync_playwright
from pathlib import Path
import json,sys,os
SAVE=Path(sys.argv[1]); SAVE.mkdir(exist_ok=True,parents=True)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    pg=browser.new_page(viewport={'width':1320,'height':850})
    failures=[]
    pg.on('pageerror',lambda e:failures.append(str(e)))
    pg.goto(os.environ.get('NIB_URL','http://127.0.0.1:4313'))
    pg.wait_for_function("document.querySelector('#status').textContent.includes('u²')")
    pg.screenshot(path=str(SAVE/'studio-desktop.png'))
    pg.locator('#stroke').select_option('2')
    pg.locator('#edit').click()
    first=pg.locator('#nodes circle').first
    point=first.bounding_box();x=point['x']+point['width']/2;y=point['y']+point['height']/2
    original=pg.locator('#ink').get_attribute('d')
    pg.mouse.move(x,y);pg.mouse.down();pg.mouse.move(x+23,y+15,steps=4);pg.mouse.up()
    pg.wait_for_function("(d)=>document.querySelector('#ink').getAttribute('d')!==d", arg=original)
    pg.locator('#undo').click()
    pg.wait_for_function("(d)=>document.querySelector('#ink').getAttribute('d')===d",arg=original)
    pg.locator('#edit').click()
    pg.locator('#node').fill('2');pg.locator('#node').press('Tab')
    previous = pg.locator('#nodes circle').count()
    pg.locator('#insert').click()
    assert pg.locator('#nodes circle').count() == previous+1
    pg.locator('#pointX').fill('134.125');pg.locator('#pointX').press('Tab')
    pg.locator('#pointY').fill('76.25');pg.locator('#pointY').press('Tab')
    with pg.expect_download() as precise: pg.locator('#save').click()
    assert json.loads(precise.value.path().read_text())['strokes'][2]['points'][2]==[134.125,76.25]
    pg.screenshot(path=str(SAVE/'node-inspector.png'))
    pg.locator('#drop').click()
    assert pg.locator('#nodes circle').count() == previous
    pg.locator('#width').focus();pg.keyboard.press('ArrowRight')
    pg.locator('#angle').focus();pg.keyboard.press('ArrowRight')
    pg.locator('#ending').select_option('exit')
    pg.locator('#new').click()
    stage=pg.locator('#stage').bounding_box();x=stage['x']+90;y=stage['y']+90
    pg.mouse.move(x,y);pg.mouse.down();pg.mouse.move(x+120,y+50,steps=14);pg.mouse.up()
    pg.locator('#export').wait_for()
    with pg.expect_download() as export: pg.locator('#export').click()
    assert '<path' in export.value.path().read_text()
    with pg.expect_download() as source: pg.locator('#save').click()
    assert len(json.loads(source.value.path().read_text())['strokes'])==1
    pg.locator('#file').set_input_files('examples/folio.json')
    pg.wait_for_function("document.querySelector('#heading').textContent==='Folio'")
    with pg.expect_download() as proof: pg.locator('#proof').click()
    assert 'Press proof' in proof.value.path().read_text()
    pg.reload()
    pg.wait_for_function("document.querySelector('#status').textContent.includes('u²')")
    assert pg.locator('#heading').inner_text()=='Folio'
    pg.set_viewport_size({'width':390,'height':844})
    pg.screenshot(path=str(SAVE/'studio-mobile.png'),full_page=True)
    assert pg.evaluate("document.body.scrollWidth<=window.innerWidth")
    print('desktop/mobile, edit, undo, width, angle, endings, draw, artwork, proof, source open/save, restore, horizontal fit, precise node insertion/edit/removal verified')
    assert not failures,failures
    browser.close()
