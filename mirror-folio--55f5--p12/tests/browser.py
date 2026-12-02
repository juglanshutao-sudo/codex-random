"""Exercise desktop and touch workflows. Run from the project root."""
import functools
import http.server
import json
import pathlib
import tempfile
import threading
from xml.etree import ElementTree as ET

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evidence'
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def run():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}'
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        errors = []
        desktop = browser.new_page(viewport={'width': 1440, 'height': 900})
        desktop.on('pageerror', lambda exc: errors.append(str(exc)))
        desktop.goto(url)
        desktop.get_by_role('button', name='Studio notes').click()
        assert desktop.locator('dialog').is_visible()
        desktop.keyboard.press('Escape')
        desktop.get_by_role('button', name='Triangle', exact=True).click()
        assert 'Triangle' in desktop.locator('#plate-title').text_content()
        desktop.get_by_role('button', name='Hexagon', exact=True).click()
        desktop.get_by_label('Edition seed').fill('2249')
        desktop.get_by_label('Edition seed').press('Enter')
        desktop.get_by_label('Launch angle').focus()
        desktop.keyboard.press('ArrowRight')
        desktop.get_by_role('button', name='Replay trace').click()
        desktop.wait_for_function("Number(document.querySelector('#frame').value) >= 3")
        desktop.get_by_role('button', name='Pause trace').click()
        paused = desktop.locator('#frame').input_value()
        desktop.wait_for_timeout(420)
        assert desktop.locator('#frame').input_value() == paused
        desktop.locator('#frame').focus()
        desktop.keyboard.press('End')
        before = desktop.locator('#plate').inner_html()
        svg = pathlib.Path(tmp) / 'plate.svg'
        settings = pathlib.Path(tmp) / 'plate.json'
        for button, path in [('Pull SVG print', svg), ('Save settings', settings)]:
            with desktop.expect_download() as pending:
                desktop.get_by_role('button', name=button).click()
            pending.value.save_as(path)
        ns = {'svg': 'http://www.w3.org/2000/svg'}
        art = ET.parse(svg).getroot()
        meta = json.loads(art.find('svg:metadata',ns).text)
        assert json.loads(settings.read_text()) == meta
        assert len(art.findall('.//svg:polyline',ns)) == 9
        assert meta['settings']['seed'] == 2249 and meta['settings']['angle'] == 32
        desktop.get_by_role('button', name='Juniper ink').click()
        for path in [svg,settings]:
            with desktop.expect_file_chooser() as chooser:
                desktop.get_by_role('button',name='Open print').click()
            chooser.value.set_files(str(path))
            desktop.wait_for_function("document.querySelector('#status').textContent.startsWith('Print reopened')")
            assert desktop.locator('#plate').inner_html() == before
            desktop.get_by_role('button', name='Juniper ink').click()
        desktop.locator('#file').set_input_files({'name':'damaged.json','mimeType':'application/json','buffer':b'{}'})
        desktop.wait_for_function("document.querySelector('#status').textContent.startsWith('Choose a Mirror')")
        desktop.get_by_label('Edition seed').fill('oops')
        desktop.get_by_label('Edition seed').press('Enter')
        assert desktop.get_by_label('Edition seed').get_attribute('aria-invalid') == 'true'
        desktop.get_by_label('Edition seed').fill('2249')
        desktop.get_by_label('Edition seed').press('Enter')
        desktop.get_by_role('button',name='Ultramarine ink').click()
        desktop.evaluate('document.activeElement.blur()')
        desktop.evaluate('document.fonts.ready')
        desktop.screenshot(path=str(EVIDENCE/'desktop.png'))
        mobile = browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1)
        mobile.on('pageerror',lambda exc: errors.append(str(exc)))
        mobile.goto(url)
        mobile.get_by_role('button',name='Triangle',exact=True).tap()
        mobile.get_by_role('button',name='Garnet ink').tap()
        mobile.get_by_role('button',name='Studio notes').tap()
        mobile.get_by_role('button',name='Close').tap()
        mobile.evaluate('window.scrollTo(0,0)')
        mobile.evaluate('document.fonts.ready')
        assert mobile.locator('#ink-name').text_content()=='Garnet'
        assert mobile.evaluate('document.documentElement.scrollWidth===innerWidth')
        mobile.screenshot(path=str(EVIDENCE/'mobile.png'),full_page=True)
        assert not errors,errors
        out={'browser': browser.version,'desktop':[1440,900],'mobile':[390,844],'pause_held_ms':420,'paused_round':int(paused),'svg_paths':9,'reopened_identical':['svg','json'],'svg_recipe':meta,'mobile_ink':'Garnet','mobile_geometry':'triangle','page_errors':errors}
        (EVIDENCE/'v1-browser.json').write_text(json.dumps(out,indent=2)+'\n')
        print(json.dumps(out,indent=2))
        browser.close()
        server.shutdown()


if __name__ == '__main__':
    run()
