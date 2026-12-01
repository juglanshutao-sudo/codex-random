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
from scipy.ndimage import map_coordinates
from scipy.spatial.distance import cdist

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

paired_rows = list(csv.DictReader((evidence/'v3/paired-predictions.csv').open()))
paired = json.loads((evidence/'v3/paired-metrics.json').read_text())
paired_index = {(r['condition'],int(r['id'])):r for r in paired_rows}
assert len(paired_rows)==len(paired_index)==1800
test_ids = np.sort(list(test))
raw = ds.data/16
rule_near = cdist(raw[split['rule']], raw[train]).min(1)
for q in [50,75,90,99]:
    assert abs(np.percentile(rule_near,q)-paired['limits'][str(q)])<1e-12
checks = {}
for kind, group in paired['results'].items():
    frames = raw[test_ids].reshape(-1,8,8)
    if kind=='right 1 px':
        frames = np.pad(frames,[(0,0),(0,0),(1,0)])[:,:,:8]
    elif kind=='down 1 px':
        frames = np.pad(frames,[(0,0),(1,0),(0,0)])[:,:8,:]
    elif kind.startswith('rotate'):
        angle = np.deg2rad(15 if '+' in kind else -15)
        y0,x0 = np.indices((8,8)) - 3.5
        coords=[np.cos(angle)*y0+np.sin(angle)*x0+3.5,
                -np.sin(angle)*y0+np.cos(angle)*x0+3.5]
        frames = np.array([map_coordinates(f,coords,order=1,mode='grid-constant') for f in frames])
    query=frames.reshape(-1,64)
    # Direct pixel search and raw linear scores independently reproduce export records.
    d=cdist(query,raw[train])
    nearest=d.min(1)
    neighbor_index=d.argmin(1)
    ln=(query @ np.array(bundle['weights']).T + np.array(bundle['bias'])).argmax(1)
    nn=ds.target[train[neighbor_index]]
    truth=ds.target[test_ids]
    for i,source in enumerate(test_ids):
        r=paired_index[kind,int(source)]
        assert int(r['truth'])==truth[i] and int(r['linear_guess'])==ln[i] and int(r['nn_guess'])==nn[i]
        assert abs(float(r['distance'])-nearest[i])<1e-12 and int(r['nearest_train_id'])==int(train[neighbor_index[i]])
        checks[kind,int(source)]=query[i].tolist()
    for key, limit in paired['limits'].items():
        keep=np.ones(len(truth),dtype=bool) if limit is None else nearest<=limit
        expected=[int(keep.sum()),int(((ln!=truth)&keep).sum()),int(((nn!=truth)&keep).sum()),
                  int(((ln==truth)&(nn!=truth)&keep).sum()),int(((ln!=truth)&(nn==truth)&keep).sum()),
                  int(((ln!=truth)&(nn!=truth)&keep).sum())]
        actual=group[key]
        assert expected == [actual[k] for k in ('answered','linear_wrong','nn_wrong','linear_only_correct','nn_only_correct','both_wrong')]
if '--data-only' in sys.argv:
    print('Recomputed all 1,800 paired predictions, 25 shared-coverage cohorts, 4 calibration cutoffs and 360 clean nearest neighbors.')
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
    assert '93.98%' in page.locator('#score-rule').inner_text() and '1.810' in page.locator('#distance-rule').inner_text()
    assert 'Row 3, col 4 marked' in page.locator('#pixel-caption').inner_text()
    actual_color=page.locator('#query').evaluate('(c)=>Array.from(c.getContext("2d").getImageData(99,75,1,1).data).slice(0,3)')
    assert actual_color==[255,156,89], actual_color
    page.screenshot(path=str(evidence/'v3/desktop.png'))
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=str(evidence/'v3/mobile.png'))
    page.locator('#neighbors').scroll_into_view_if_needed()
    page.locator('#neighbors').screenshot(path=str(evidence/'v3/mobile-neighbors.png'))
    assert min(float(el.evaluate('e=>getComputedStyle(e).fontSize.slice(0,-2)')) for el in page.locator('#neighbors small').all())>=11
    page.evaluate('window.scrollTo({top:0, behavior:"instant"})')
    page.set_viewport_size({'width':1280,'height':900})
    for case in [*bundle['cases'],{'id':46,'name':'Models disagree'}]:
        page.select_option('#cases',label=case['name'])
        for kind in paired['results']:
            page.select_option('#condition',kind)
            target=paired_index[kind,case['id']]
            state=page.evaluate('currentInspection')
            assert np.allclose(state['inputPixels'],checks[kind,case['id']],atol=1e-12)
            assert state['linear']['guess']==int(target['linear_guess'])
            assert state['nearestNeighbor']['guess']==int(target['nn_guess'])
            for key in paired['limits']:
                page.select_option('#policy',key)
                status=page.evaluate('currentInspection.sharedPolicy')
                limit=paired['limits'][key]
                assert status['accepted']==(limit is None or float(target['distance'])<=limit)
                assert page.locator('#paired .current').count()==1
    page.select_option('#cases',label='Wrong · accepted')
    page.select_option('#condition','right 1 px')
    page.select_option('#policy','90')
    assert page.locator('#status').inner_text().lower().startswith('held')
    assert 'hold' in page.locator('#score-rule').inner_text() and 'hold' in page.locator('#distance-rule').inner_text()
    with page.expect_download() as inspection:
        page.click('#save')
    decoded=json.loads(Path(inspection.value.path()).read_text())
    assert decoded==page.evaluate('currentInspection')
    assert decoded['source']==129 and decoded['linear']['guess']==3 and decoded['truth']==8
    page.locator('#compare').scroll_into_view_if_needed()
    page.locator('#compare').screenshot(path=str(evidence/'v3/paired.png'))
    with page.expect_download() as csv_download:
        page.get_by_text('Download paired predictions',exact=True).click()
    assert Path(csv_download.value.path()).read_bytes()==(evidence/'v3/paired-predictions.csv').read_bytes()
    with page.expect_download() as original_download:
        page.locator('#stress a[download]').click()
    assert Path(original_download.value.path()).read_bytes()==(evidence/'test-predictions.csv').read_bytes()
    for case in bundle['cases']:
        r = next(r for r in rows if r['condition']==case['kind'] and int(r['id'])==case['id'])
        result = page.evaluate('pixels => classify(pixels)',case['pixels'])
        assert abs(result['conf']-float(r['confidence']))<1e-10
        assert result['accepted'] == (r['accepted']=='True')
        assert result['guess']==int(r['guess']) and result['ranked'][0]['id']==int(r['neighbor_train_id'])
    original_hashes = {file:file.read_bytes() for file in (root/'examples').glob('digit-*.png')}
    for file in sorted(original_hashes):
        i = int(file.stem.split('-')[1])
        ref = next(r for r in clean if int(r['id'])==i)
        page.set_input_files('#file',str(file))
        page.wait_for_function("name => document.querySelector('#source').textContent.includes(name)",arg=file.name)
        assert page.locator('#guess').inner_text()==ref['guess']
        assert abs(float(page.locator('#confidence').inner_text().strip('%'))/100-float(ref['confidence']))<.00051
        assert page.locator('#neighbors .rank').first.inner_text()=='#'+ref['neighbor_train_id']
    page.select_option('#condition','right 1 px')
    with page.expect_download() as user_download:
        page.click('#save')
    record=json.loads(Path(user_download.value.path()).read_text())
    assert record['truth'] is None and record['source'] is None and record['filename']==file.name
    assert record['transform']=='right 1 px' and record['originalPixels']!=record['inputPixels']
    assert original_hashes == {name:name.read_bytes() for name in original_hashes}
    blank = io.BytesIO()
    Image.new('RGB',(96,64),'white').save(blank,format='PNG')
    page.set_input_files('#file',{'name':'blank.png','mimeType':'image/png','buffer':blank.getvalue()})
    page.wait_for_function("document.querySelector('#source').textContent.includes('blank.png')")
    assert 'no usable ink' in page.locator('#reason').inner_text()
    page.set_input_files('#file',{'name':'bad.txt','mimeType':'text/plain','buffer':b'not a picture'})
    page.wait_for_function("document.querySelector('#feedback').textContent.includes('Choose a PNG')")
    assert 'blank.png' in page.locator('#source').text_content()
    page.set_viewport_size({'width':320,'height':720})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.set_viewport_size({'width':390,'height':844})
    page.select_option('#cases',label='Low evidence · held')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert 'hold' in page.locator('#score-rule').inner_text() and 'pass' in page.locator('#distance-rule').inner_text()
    assert page.locator('#pixel-caption').inner_text()=='normalized pixels'
    assert not errors, errors
    print('Verified 1,800 independent paired predictions, 25 cohorts, 200 interactive policy/transform combinations, JSON and 2 CSV downloads, 3 PNG imports, invalid/blank states and final screenshots.')
    print('Chromium', browser.version)
    browser.close()
