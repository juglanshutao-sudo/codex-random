"""Run the V3 authoring exercise, writing its outputs to an explicit directory."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import sys
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]);out.mkdir(parents=True, exist_ok=True)
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=base))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for width,height,device in [(1200,900,'desktop'),(390,844,'phone')]:
        ctx=browser.new_context(viewport={'width':width,'height':height},has_touch=device=='phone',is_mobile=device=='phone')
        page=ctx.new_page()
        issues=[]
        page.on('pageerror',lambda e:issues.append(str(e)))
        page.goto(url)
        page.locator('#file').set_input_files(base/'examples/eaves-before.lastwords.json')
        page.wait_for_function("document.querySelector('#heading').textContent==='The porch light'")
        def activate(sel):
            loc=page.locator(sel)
            if device=='phone':loc.tap()
            else:
                loc.focus()
                page.keyboard.press('Enter')
        activate('#source')
        page.locator('#inputsource').fill('rain on tin')
        page.locator('#retain').select_option('manual')
        activate('#arrange')
        assert page.locator('#origin').input_value()=='0'
        page.locator('#origin').select_option('2')
        assert page.locator('#previewline').text_content()=='I come home smelling of rain.'
        page.locator('#destination').select_option('2')
        page.locator('#origin').select_option('1')  # currently assigned: exchange with blank
        assert 'Unwritten' in page.locator('#sequence li').nth(1).inner_text()
        page.locator('#origin').select_option('0')
        page.locator('#destination').select_option('1')
        page.locator('#origin').select_option('1')
        page.locator('#destination').select_option('2')
        assert page.locator('#previewline').text_content()=='The roof names the tin'
        page.evaluate('document.fonts.ready')
        assert page.locator('#placement').evaluate('e=>e.scrollWidth<=e.clientWidth')
        page.wait_for_timeout(550)  # capture after the native touch highlight fades
        page.screenshot(path=out/f'placement-{device}.png')
        activate('#keep-placement')
        assert '3 retained, 0 new' in page.locator('#formhint').inner_text()
        activate('#arrange')
        page.locator('#origin').select_option('blank')
        page.keyboard.press('Escape')
        activate('#apply')
        rows=page.locator('.body')
        assert [r.input_value() for r in rows.all()]==['I come home smelling of','My mother keeps the porch light','The roof names the']
        rows.nth(2).fill('At my heel a coin sings against')
        page.locator('#tail').fill('.')
        page.reload()
        assert rows.nth(2).input_value()=='At my heel a coin sings against'
        activate('#read')
        assert page.locator('#extracted').text_content()=='rain on tin'
        assert page.locator('#verse').inner_text().splitlines()==['I come home smelling of rain.','My mother keeps the porch light on.','At my heel a coin sings against tin.']
        if device=='desktop':
            for btn,ext in [('#save','lastwords.json'),('#export','txt')]:
                with page.expect_download() as dl:activate(btn)
                dl.value.save_as(out/f'eaves-after.{ext}')
            page.pdf(path=str(out/'eaves-after.pdf'),format='A4')
        activate('#back');activate('#undo')
        assert [r.input_value() for r in rows.all()]==['The roof names the','My mother keeps the porch light','I come home smelling of']
        assert not issues,issues
        print(device,width,height,'manual recovery, occupied-origin exchange, cancellation, edited proof, reload and restore passed')
        ctx.close()
    browser.close()
server.shutdown()
