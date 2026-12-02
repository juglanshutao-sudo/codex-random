"""Exercise the complete workflow in Chromium and export evidence."""
from pathlib import Path
from functools import partial
from threading import Thread
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import hashlib
import wave
from playwright.sync_api import sync_playwright

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / 'evidence'
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=ROOT))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
    print('Chromium', browser.version, flush=True)
    for width, height in [(1440, 1000), (390, 844)]:
        page = browser.new_page(viewport={'width': width, 'height': height}, has_touch=width<500, accept_downloads=True)
        page.add_init_script("""window.peak = 0;
        const Native = AudioContext;
        window.AudioContext = class extends Native {
            createBufferSource() {
                const n=super.createBufferSource(), connect=n.connect.bind(n), meter=this.createAnalyser();
                n.connect=(target)=>{connect(meter);meter.connect(target);return target;};
                const buf=new Float32Array(meter.fftSize);
                let scans=0;
                const interval=setInterval(()=>{meter.getFloatTimeDomainData(buf);
                    window.peak=Math.max(window.peak,...buf.map(Math.abs));if(++scans>220)clearInterval(interval);},20);
                return n;
            }
        };""")
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        canvas = page.locator('canvas')
        box = canvas.bounding_box()
        if width < 500:
            canvas.tap(position={'x': box['width']*.55, 'y': box['height']*.94})
        else:
            page.mouse.move(box['x']+box['width']*.35,box['y']+box['height']*.96)
            page.mouse.down()
            page.mouse.move(box['x']+box['width']*.8,box['y']+box['height']*.93,steps=17)
            page.mouse.up()
        assert 'edited spectral cells' in page.locator('#status').inner_text()
        with page.expect_download() as project:
            page.locator('#project').click()
        project_path = project.value.path()
        with page.expect_download() as first_wav:
            page.locator('#export').click()
        path = first_wav.value.path()
        checksum = hashlib.sha256(path.read_bytes()).hexdigest()
        with wave.open(str(path)) as w:
            assert (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes()) == (1,2,16000,64000)
        page.locator('#demo').click()
        page.locator('#file').set_input_files({'name':'saved.json','mimeType':'application/json','buffer':project_path.read_bytes()})
        page.wait_for_function("document.querySelector('#status').textContent.startsWith('Opened') || document.querySelector('#status').hasAttribute('data-error')", timeout=5000)
        assert page.locator('#status').inner_text().startswith('Opened'), page.locator('#status').inner_text()
        with page.expect_download() as second_wav:
            page.locator('#export').click()
        assert checksum==hashlib.sha256(second_wav.value.path().read_bytes()).hexdigest()
        page.get_by_text('Difference',exact=True).click()
        page.locator('#play').click()
        page.wait_for_function('window.peak > 0.002',timeout=5000)
        print(f'{width} × {height}: save, open, bin mask, WAV identity {checksum[:12]}, played difference peak {page.evaluate("window.peak"):.5f}, decoded WAV input')
        page.locator('#play').click()
        page.get_by_text('Edited',exact=True).click()
        assert page.evaluate('document.documentElement.scrollWidth')<=width
        page.evaluate('window.scrollTo(0,0)')
        page.screenshot(path=EVIDENCE / ('mobile.png' if width<500 else 'desktop.png'),full_page=True)
        if width>=500:
            (EVIDENCE / 'edited-demo.wav').write_bytes(path.read_bytes())
        page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'})
        page.locator('#status[data-error]').wait_for()
        assert page.locator('#source').inner_text()=='Four rising tones'
        page.locator('#file').set_input_files({'name':'check.wav','mimeType':'audio/wav','buffer':path.read_bytes()})
        page.wait_for_function("document.querySelector('#source').textContent==='check.wav'", timeout=5000)
        assert page.locator('#duration').inner_text()=='4.00 s'
        page.close()
