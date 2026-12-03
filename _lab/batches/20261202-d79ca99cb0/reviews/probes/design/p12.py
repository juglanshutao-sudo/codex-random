"""Draw a six-frame original in the browser, export the disc and compare each PDF-sampled GIF frame with independently rasterized artwork."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageStat
from xml.etree import ElementTree as ET
from math import isclose
import os, shutil
import threading, functools, json, subprocess
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import sys
root, out, fixtures = map(Path, sys.argv[1:4])
stage = sys.argv[4]

class Quiet(SimpleHTTPRequestHandler):

    def log_message(self, *a):
        pass
server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium') or shutil.which('google-chrome'), args=['--no-sandbox', '--disable-dev-shm-usage'])
    page = b.new_page()
    page.goto(f'http://127.0.0.1:{server.server_port}')
    page.once('dialog', lambda d: d.accept())
    page.locator('#new').click()
    assert page.locator('#frames button').count() == 6
    page.locator('#title').fill('Signal blade')
    page.locator('#title').press('Enter')
    for i in range(6):
        page.locator('#frames button').nth(i).click()
        if i == 5:
            continue
        page.locator('#add').click()
        page.locator('#draw').focus()
        for j in range(i + 1):
            page.keyboard.press('Shift+ArrowLeft')
        page.keyboard.press(']')
        for j in range(3):
            page.keyboard.press('Shift+ArrowRight')
        page.locator('#swatches button').nth(i).click()

    def download(id, file):
        with page.expect_download() as d:
            page.locator('#' + id).click()
        d.value.save_as(out / file)
    download('save', 'own.json')
    download('print', 'browser-disc.svg')
    download('film', 'browser-mirror.svg')
    score = json.loads((out / 'own.json').read_text())
    assert [len(f) for f in score['frames']] == [1, 1, 1, 1, 1, 0]
    page.reload()
    assert page.locator('#title').input_value() == 'Signal blade'
    page.once('dialog', lambda d: d.accept())
    page.locator('#new').click()
    page.locator('#file').set_input_files(out / 'own.json')
    page.wait_for_function("document.querySelector('#title').value==='Signal blade'")
    old = fixtures / 'signal-blade.json'
    assert json.loads(old.read_text()) == score
    page.locator('#file').set_input_files(old)
    page.wait_for_function("document.querySelector('#title').value==='Signal blade'")
    if stage == 'v3':
        page.locator('#frames button').nth(0).click()
        page.locator('#ghostPrev').click()
        page.locator('#ghostNext').click()
        assert page.locator('#ghostPrev').inner_text() == '前 06' and page.locator('#ghostNext').inner_text() == '后 02'
        assert page.locator('#draw .previous polygon').count() == 0 and page.locator('#draw .next polygon').count() == 1
        page.locator('#opacity').fill('85')
        assert page.locator('#draw .next').get_attribute('opacity') == '0.85'
        page.locator('#back').click()
        assert '06 / 06' in page.locator('#current').inner_text()
        assert page.locator('#draw .previous polygon').count() == 1 and page.locator('#draw .next polygon').count() == 1
        page.locator('#forward').click()
        download('film', 'ghosts-on.svg')
        assert (out / 'ghosts-on.svg').read_bytes() == (out / 'browser-mirror.svg').read_bytes()
        page.set_viewport_size({'width': 390, 'height': 844})
        page.locator('#forward').click()
        assert page.locator('#current').inner_text() == '02 / 06' and page.evaluate('document.documentElement.scrollWidth===innerWidth')
        page.screenshot(path=str(out / 'independent-onion-mobile.png'))
        print('Original V1 input exactly replayed. Blank-neighbor outline count 0, next 1; wrap 1→6→1→2; opacity 85%; ghosts-on export identical, mobile overflow absent.')
    download('save', 'reopened.json')
    assert json.loads((out / 'reopened.json').read_text()) == score
    bad = {**score, 'fps': 19}
    (out / 'bad.json').write_text(json.dumps(bad))
    page.locator('#file').set_input_files(out / 'bad.json')
    page.wait_for_function("document.querySelector('#status').innerText.includes('打开失败')")
    assert page.locator('#title').input_value() == 'Signal blade'
    page.locator('#frames button').nth(5).click()
    page.locator('#mirrorTab').click()
    page.locator('#plateView svg').screenshot(path=str(out / 'blank-mirror-browser.png'))
    print('UI drew 5 distinct asymmetric shapes + 1 intentionally blank, recovered draft, reopened equal JSON, rejected FPS 19, downloaded two SVGs.', flush=True)
    b.close()
server.shutdown()
subprocess.run(['node', 'export.js', str(out / 'own.json'), str(out)], cwd=root, check=True)
subprocess.run([sys.executable, 'render_edition.py', str(out)], cwd=root, check=True)
assert (out / 'browser-disc.svg').read_bytes().rstrip() == (out / 'disc.svg').read_bytes().rstrip()
assert (out / 'browser-mirror.svg').read_bytes().rstrip() == (out / 'mirror.svg').read_bytes().rstrip()
page_info = subprocess.check_output(['pdfinfo', str(out / 'disc.pdf')], text=True, env={**os.environ, 'LC_ALL': 'C'})
assert '(A4)' in page_info
print(page_info.split('Page size:')[1].splitlines()[0])
plate = ET.parse(out / 'disc.svg').getroot()
svg = '{http://www.w3.org/2000/svg}'
cells = [g for g in plate.iter(svg + 'g') if g.get('transform', '').startswith('rotate(')]
assert len(cells) == 6
for i, g in enumerate(cells):
    assert g.get('transform') == f'rotate({i * 60})'
    slot = g.find(svg + 'rect')
    assert slot.get('width') == '1.5' and slot.get('height') == '10'
trace = json.loads((out / 'sampling.json').read_text())['samples']
for k, s in enumerate(trace):
    assert isclose(s['angle'], -k * 30) and s['open'] == (k % 2 == 0)
    if s['open']:
        assert s['cell'] == k // 2 % 6
cols = {'pine': '#194e49', 'vermilion': '#d45635', 'clay': '#ae3d2e', 'cream': '#fff0cc', 'gold': '#e5aa31', 'umber': '#382f32'}
gif = Image.open(out / 'mirror.gif')
assert gif.n_frames == 6
refs = []
for f in score['frames']:
    im = Image.new('RGB', gif.size, '#fbf1d6')
    for p in f:
        ImageDraw.Draw(im).polygon([(x * im.width / 100, y * im.height / 100) for x, y in p['points']], fill=cols[p['ink']])
    refs.append(im)

def err(a, b):
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3
for i in range(6):
    gif.seek(i)
    actual = gif.convert('RGB')
    own = err(actual, refs[i])
    flip = err(actual, refs[i].transpose(Image.Transpose.FLIP_LEFT_RIGHT))
    idx = min(range(6), key=lambda j: err(actual, refs[j]))
    print(f'frame {i + 1} nearest={idx + 1} own={own:.3f} flipped={flip:.3f}')
    assert idx == i
    if i < 5:
        assert own < flip
    else:
        actual.save(out / 'blank-mirror-gif.png')
        bg = (251, 241, 214)
        abnormal = [(x, y) for y in range(actual.height) for x in range(actual.width) if max((abs(a - b) for a, b in zip(actual.getpixel((x, y)), bg))) > 26]
        print('blank frame background', bg, 'pixels differing >26', len(abnormal), 'bounding box', [min((x for x, y in abnormal)), min((y for x, y in abnormal)), max((x for x, y in abnormal)), max((y for x, y in abnormal))] if abnormal else None)
assert bool(abnormal) == (stage == 'v1'), 'unexpected blank window contamination result'
