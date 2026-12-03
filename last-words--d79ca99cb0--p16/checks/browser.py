"""Run real Chromium. Pass an output directory to keep the screenshots and works."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import subprocess
import sys
import tempfile
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(tempfile.mkdtemp())
out.mkdir(parents=True, exist_ok=True)
server = ThreadingHTTPServer(('127.0.0.1',0), partial(SimpleHTTPRequestHandler, directory=root))
Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/index.html'

def download(page, button, name):
    with page.expect_download() as event:
        page.locator(button).click()
    path = out / name
    event.value.save_as(path)
    return path

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox','--disable-dev-shm-usage'])
    context = browser.new_context(viewport={'width':1440,'height':900}, accept_downloads=True)
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url)
    page.evaluate('document.fonts.ready')
    assert page.locator('.line').count() == 6
    page.screenshot(path=out/'desktop.png')
    download(page,'#save','after-the-last-ferry.lastwords.json')
    page.locator('#read').focus()
    page.keyboard.press('Enter')
    assert 'last blue stub. Across the river' in page.locator('#verse').inner_text()
    assert page.locator('#extracted').text_content() == 'the river keeps\na second sky.'
    page.screenshot(path=out/'proof.png')
    page.pdf(path=str(out/'after-the-last-ferry.pdf'), format='A4', display_header_footer=False)
    extracted_pdf = subprocess.check_output(['pdftotext','-layout',str(out/'after-the-last-ferry.pdf'),'-'],text=True)
    assert all(t in extracted_pdf for t in ['After the last ferry','the river keeps','Low water','last blue stub. Across the river'])
    print('Original English sample saved as editable JSON and A4 PDF. Both readings and source credit found in PDF text.')
    page.locator('#new').click()
    page.locator('#namefield').fill('雨中过桥')
    page.locator('#inputsource').fill('灯影||落在')
    page.locator('#mode').select_option('marks')
    page.locator('#apply').click()
    assert 'both sides' in page.locator('#formerror').inner_text()
    page.locator('#inputsource').fill('灯影|落在\n\n河|心。')
    page.locator('#creditfield').fill('原创引句《渡口》')
    page.locator('#apply').click()
    assert page.locator('.line').count()==4
    for i,part in enumerate(['船头挑起一盏','那圈金色先','昨夜的窄','最后摇进我的掌']):
        page.locator('.body').nth(i).fill(part)
    page.locator('#stanza').check()
    page.locator('#tail').fill('！')
    page.locator('#tail').fill('x')
    assert page.locator('#tail').input_value() == '！'
    page.locator('.body').nth(0).focus()
    page.keyboard.press('Enter')
    assert page.locator('.body').nth(1).evaluate('e=>e===document.activeElement')
    page.locator('#down').click()
    assert page.locator('.body').nth(2).input_value()=='那圈金色先'
    page.locator('#up').click()
    assert page.locator('.body').nth(1).input_value()=='那圈金色先'
    page.reload()
    assert page.locator('.body').nth(3).input_value()=='最后摇进我的掌'
    assert page.locator('.line.stanza').count()==1
    draft = download(page,'#save','crossing.lastwords.json')
    raw=json.loads(draft.read_text())
    assert raw['rows'][3]['tail']=='！'
    page.locator('#file').set_input_files({'name':'broken.json','mimeType':'application/json','buffer':b'{}'})
    page.wait_for_function("document.querySelector('#notice').textContent.includes('Could not open')")
    assert page.locator('.body').nth(3).input_value()=='最后摇进我的掌'
    # Open the file in a fresh browser context (no autosave exists).
    phone = browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,accept_downloads=True)
    mobile=phone.new_page()
    mobile.on('pageerror',lambda e: errors.append(str(e)))
    mobile.goto(url)
    mobile.locator('#file').set_input_files(draft)
    mobile.wait_for_function("document.querySelector('#heading').textContent==='雨中过桥'")
    mobile.locator('.end').nth(2).tap()
    assert mobile.locator('#location').inner_text()=='Source L3 · word 1'
    mobile.locator('.body').nth(2).fill('昨夜悄悄涨宽的')
    mobile.locator('.body').nth(2).blur()
    mobile.evaluate('window.scrollTo(0,0)')
    mobile.evaluate('document.fonts.ready')
    assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
    mobile.wait_for_timeout(550)  # allow Chromium's native tap highlight to fade
    mobile.screenshot(path=out/'phone.png')
    mobile.locator('#read').tap()
    assert mobile.locator('#extracted').text_content()=='灯影落在\n\n河心。'
    expected='船头挑起一盏灯影\n那圈金色先落在\n昨夜悄悄涨宽的河\n\n最后摇进我的掌心！'
    text=download(mobile,'#export','crossing.txt').read_text()
    assert expected in text and '灯影落在\n\n河心。' in text and '原创引句《渡口》' in text
    download(mobile,'#save','crossing.lastwords.json')
    mobile.pdf(path=str(out/'crossing.pdf'),format='A4',display_header_footer=False)
    mobile.locator('#back').tap()
    mobile.locator('#source').tap()
    mobile.locator('#inputsource').fill('灯影|落在')
    mobile.locator('#apply').tap()
    assert mobile.locator('.line').count()==2
    mobile.locator('#undo').tap()
    assert mobile.locator('.line').count()==4 and mobile.locator('.body').nth(2).input_value()=='昨夜悄悄涨宽的'
    assert not errors,errors
    print('PASS: keyboard editing, touch selection, source line 3 across a blank, body transposition, punctuation rejection, stanza, autosave reload, JSON transfer to fresh context, two readings with distinct punctuation, source shortening + recovery.')
    print('Viewport checks: 1440×900 writing and proof; 390×844 touch edit, no horizontal overflow. Chromium',browser.version)
    browser.close()
