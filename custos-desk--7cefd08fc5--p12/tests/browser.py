"""Exercise normal browser entry points, local downloads and the actual oscillator."""
import argparse
import functools
import json
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, required=True)
out = parser.parse_args().out.resolve()
out.mkdir(parents=True, exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1320,'height':940}, accept_downloads=True)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_selector('[data-cell="0"]')
    page.locator('[data-cell="4"]').click()
    assert page.locator('#notes').input_value() == 'E4-F4 G4-F4'
    page.locator('#width').select_option('440')
    page.locator('#opening').select_option('C3')
    page.locator('#notes').fill('E4-F4 A4-G4')
    page.locator('.apply').click()
    page.locator('#play').click()
    page.wait_for_function("document.querySelector('#status').textContent.includes('Playing')")
    page.locator('#play').click()
    assert page.locator('#status').inner_text() == 'Rehearsal stopped.'
    with page.expect_download() as pending: page.locator('#gabc').click()
    pending.value.save_as(out/'exchange.gabc')
    assert '(c3)' in (out/'exchange.gabc').read_text()
    page.screenshot(path=out/'desktop.png', full_page=True)
    with page.expect_download() as pending: page.locator('#svg').click()
    pending.value.save_as(out/'score.svg')
    svg = ET.parse(out/'score.svg').getroot()
    assert len(svg.findall(".//*[@data-cell]")) == 12 and len(svg.findall(".//*[@data-guide]")) >= 1
    with page.expect_download() as pending: page.locator('#save').click()
    pending.value.save_as(out/'score.json')
    doc = json.loads((out/'score.json').read_text())
    assert doc['syllables'][4]['groups'][1] == ['A4','G4'] and doc['clef'] == 'C3'
    page.locator('#add').click()
    assert page.locator('#counter').inner_text().endswith('13')
    page.locator('#file').set_input_files(out/'score.json')
    page.wait_for_function("document.querySelector('#status').textContent==='Opened score.'")
    assert page.locator('#counter').inner_text().endswith('12')
    page.reload()
    page.wait_for_selector('[data-cell="0"]')
    assert page.locator('#opening').input_value() == 'C3'
    page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
    page.wait_for_function("document.querySelector('#status').textContent.includes('Import failed')")
    assert page.locator('#counter').inner_text().endswith('12')
    page.locator('#lyric').fill('W'*45)
    page.locator('.apply').click()
    assert page.locator('#svg').is_disabled() and 'Syllable 1' in page.locator('#layoutError').inner_text()
    page.locator('#file').set_input_files(root/'examples/morning.json')
    page.wait_for_function("document.querySelector('#status').textContent==='Opened score.'")
    page.set_viewport_size({'width':390,'height':844})
    page.locator('[data-cell="2"]').click()
    page.locator('[data-cell="2"]').focus()
    page.keyboard.press('ArrowRight')
    assert page.locator('#lyric').input_value() == 'tu-'
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=out/'mobile.png', full_page=True)
    page.locator('.jump').click()
    page.locator('#lyric').fill('tū-')
    page.locator('.apply').click()
    assert page.locator('[data-cell="3"] text').text_content() == 'tū-'
    page.screenshot(path=out/'mobile-editor.png')
    page.locator('#file').set_input_files(out/'exchange.gabc')
    page.wait_for_function("document.querySelector('#status').textContent==='Opened score.'")
    assert page.locator('#opening').input_value()=='C3'
    assert page.locator('#counts').inner_text()=='12 syllables · 23 pitched notes'
    page.locator('[data-cell="4"]').click()
    assert page.locator('#notes').input_value()=='E4-F4 A4-G4'
    page.locator('#file').set_input_files({'name':'bad.gabc','mimeType':'text/plain','buffer':b'name: Test;\n%%\n(c2) no(fv) (::)'})
    page.wait_for_function("document.querySelector('#status').textContent.includes('Import failed')")
    assert page.locator('#notes').input_value()=='E4-F4 A4-G4'
    page.locator('#notes').fill('B5')
    page.locator('.apply').click()
    page.locator('#gabc').click()
    assert 'outside GABC' in page.locator('#status').inner_text()
    assert page.locator('#notes').input_value()=='B5' and not page.locator('#svg').is_disabled()
    measurement=page.evaluate("""async () => {
      const {sound}=await import('./audio.mjs');
      const c=new OfflineAudioContext(1,24000,48000);
      sound(c,{midi:69},0,.5);
      const a=(await c.startRendering()).getChannelData(0);
      let crossings=0; for(let i=4801;i<19200;i++)if(a[i-1]<=0 && a[i]>0)crossings++;
      return {frequency: crossings/.3,peak: Math.max(...a)};
    }""")
    assert abs(measurement['frequency']-440)<4 and measurement['peak']>.08
    assert errors == [], errors
    browser.close()
server.shutdown()
print(json.dumps({'viewport':[390,844],'actions':'edit, clef, width, play, stop, SVG, JSON, import, reload, invalid import, too-wide syllable, mobile key select and edit, GABC round trip, notation limits and invalid GABC','audio':measurement,'uncaught':errors},indent=2))
