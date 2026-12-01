"""Independent artifact checks, image import/cross-runtime agreement and screenshots."""
import csv
import io
import json
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.datasets import load_digits

root = Path(__file__).resolve().parent
evidence = root/'evidence'
bundle = json.loads((root/'web/model.js').read_text().removeprefix('window.INK = ').removesuffix(';\n'))
rows = list(csv.DictReader((evidence/'test-predictions.csv').open()))
split = json.loads((evidence/'splits.json').read_text())
ds = load_digits()
test = set(split['test'])
train = np.array(split['train'])
groups = [v for ids in split.values() for v in ids]
assert len(groups) == len(set(groups)) == len(ds.data)
assert len(rows) == 5*len(test)
for cond, m in bundle['metrics'].items():
    subset = [r for r in rows if r['condition']==cond]
    assert {int(r['id']) for r in subset} == test and len(subset)==len(test)
    assert sum(r['guess']!=r['truth'] for r in subset)==m['wrong']
    assert sum(r['accepted']=='True' for r in subset)==m['accepted']
    assert sum(r['guess']!=r['truth'] and r['accepted']=='True' for r in subset)==m['accepted_wrong']
clean = [r for r in rows if r['condition']=='clean']
for r in clean:
    i = int(r['id'])
    sq = np.sum((ds.data[train]-ds.data[i])**2, axis=1)
    nearest = train[np.argmin(sq)]
    assert int(r['neighbor_train_id'])==nearest and abs(float(r['distance'])-np.sqrt(sq.min())/16)<1e-10

if '--data-only' in sys.argv:
    print('Verified 1,800 prediction rows against 5 summaries, 4 disjoint index sets, and 360 independent nearest neighbors.')
    raise SystemExit(0)

from playwright.sync_api import sync_playwright

with ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=root)) as server, sync_playwright() as p:
    Thread(target=server.serve_forever, daemon=True).start()
    browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1280,'height':900}, device_scale_factor=1)
    errors = []
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
    page.select_option('#cases',label='Wrong · accepted')
    assert 'Row ' in page.locator('#reason').inner_text()
    page.screenshot(path=str(evidence/'desktop.png'))
    for case in bundle['cases']:
        r = next(r for r in rows if r['condition']==case['kind'] and int(r['id'])==case['id'])
        result = page.evaluate('pixels => classify(pixels)',case['pixels'])
        assert abs(result['conf']-float(r['confidence']))<1e-10
        assert result['accepted'] == (r['accepted']=='True')
        assert result['guess']==int(r['guess']) and result['ranked'][0]['id']==int(r['neighbor_train_id'])
    for file in sorted((root/'examples').glob('digit-*.png')):
        i = int(file.stem.split('-')[1])
        ref = next(r for r in clean if int(r['id'])==i)
        page.set_input_files('#file',str(file))
        page.wait_for_function("name => document.querySelector('#source').textContent.includes(name)",arg=file.name)
        assert page.locator('#guess').inner_text()==ref['guess']
        assert abs(float(page.locator('#confidence').inner_text().strip('%'))/100-float(ref['confidence']))<.00051
        assert page.locator('#neighbors .rank').first.inner_text()=='#'+ref['neighbor_train_id']
    blank = io.BytesIO()
    Image.new('RGB',(96,64),'white').save(blank,format='PNG')
    page.set_input_files('#file',{'name':'blank.png','mimeType':'image/png','buffer':blank.getvalue()})
    page.wait_for_function("document.querySelector('#source').textContent.includes('blank.png')")
    assert 'no usable ink' in page.locator('#reason').inner_text()
    page.set_input_files('#file',{'name':'bad.txt','mimeType':'text/plain','buffer':b'not a picture'})
    page.wait_for_function("document.querySelector('#feedback').textContent.includes('Choose a PNG')")
    page.set_viewport_size({'width':390,'height':844})
    page.select_option('#cases',label='Low evidence · held')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=str(evidence/'mobile.png'))
    assert not errors, errors
    print('360 independent nearest-neighbor distances, 1,800 held-out rows, 7 cross-runtime cases, 3 PNG imports, blank rejection, invalid input, screenshots and mobile width verified.')
    print('Chromium', browser.version)
    browser.close()
