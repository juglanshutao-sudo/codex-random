"""Real offline loopback workflow. Chromium binary can be overridden by CHROMIUM."""
import json, os, tempfile, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',48111),partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
with tempfile.TemporaryDirectory() as temp, sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
    errors=[]; checks=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto('http://127.0.0.1:48111/index.html'); page.locator('.comparison button').first.wait_for()
    page.screenshot(path=str(ROOT/'evidence/desktop.png'))
    assert page.locator('#result strong').inner_text()=='Tab'
    assert page.locator('.comparison b').all_inner_texts()==['170 ms','171 ms']
    marks=page.locator('#chart g[data-index="2"] circle').first.bounding_box()
    svg=page.locator('#chart').bounding_box()
    x=marks['x']+marks['width']/2; y=marks['y']+marks['height']/2
    page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+35,y,steps=5);page.mouse.up()
    assert page.locator('#result strong').inner_text()=='Esc'
    checks.append('drag L past 170 ms; Esc and ordinary L')
    page.locator('.comparison button').first.click()
    assert page.locator('#at').input_value()=='170'
    page.locator('#more').click()
    assert page.locator('#result strong').inner_text()=='Esc'
    with page.expect_download() as d: page.locator('#save').click()
    saved=Path(temp)/'session.json'; d.value.save_as(saved)
    data=json.loads(saved.read_text()); assert data['comparison'][0]['t']==170
    (ROOT/'examples/one-ms-record.json').write_text(saved.read_text()+'\n')
    checks.append('saved boundary record')
    page.locator('#preset').select_option('rolling');page.locator('#strict').click()
    assert page.locator('#result strong').inner_text()=='普通键'
    assert len(page.locator('#output .out').all())==6
    checks.append('strict replays balanced ABC')
    page.locator('#file').set_input_files(saved)
    assert page.locator('#at').input_value()=='171'
    assert page.locator('#result strong').inner_text()=='Esc'
    checks.append('download, reload and recompute')
    page.locator('#edit').click(); before=page.locator('#eventText').input_value()
    page.locator('#eventText').fill('[{"t": 1, "key":"A","edge":"up"}]');page.locator('#apply').click()
    assert '无对应按下' in page.locator('#editError').inner_text()
    page.locator('#eventText').fill(before);page.locator('#apply').click();assert not page.locator('#editor').is_visible()
    checks.append('invalid release rejected; same dialog recovers')
    page.locator('#editRules').click()
    rules=json.loads(page.locator('#ruleText').input_value())
    rules[0]['action']='Space';page.locator('#ruleText').fill(json.dumps(rules))
    page.locator('#apply').click()
    assert page.locator('#result strong').inner_text()=='Space'
    checks.append('changed JK output to Space; recalculated the host stream')
    page.locator('#play').click();page.wait_for_timeout(740);page.locator('#play').click()
    assert page.locator('.step.current').count()==1;checks.append('step replay and pause')
    page.locator('#record').click();page.keyboard.down('j');page.keyboard.up('j')
    page.locator('#record').click(); assert '已录入 2' in page.locator('#status').inner_text()
    assert page.locator('#edge option').count()==2
    checks.append('focus-scoped recording with browser keydown/keyup')
    page.keyboard.press('k');assert page.locator('#edge option').count()==2
    bad=Path(temp)/'bad.json';bad.write_text('??')
    page.locator('#file').set_input_files(bad);assert '打开失败' in page.locator('#status').inner_text()
    page.locator('#file').set_input_files(saved);assert page.locator('#at').input_value()=='171'
    checks.append('malformed file retains state and valid file reopens')
    page.set_viewport_size({'width':390,'height':844});page.locator('#preset').select_option('nested')
    page.evaluate('window.scrollTo(0,0)');page.screenshot(path=str(ROOT/'evidence/narrow.png'),full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('.comparison button').last.click()
    assert page.locator('#result strong').inner_text()=='Esc'
    checks.append('390px no horizontal overflow; change boundary')
    assert not errors,errors
    print(json.dumps({'browser':browser.version,'entry':'offline loopback HTTP','checks':checks,'page_errors':errors},ensure_ascii=False,indent=2))
    browser.close()
