"""Recheck the cut oracle, regenerate each sample, and replay its saved PNG."""
import hashlib
import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import PIL
from PIL import Image

import patch_parlor as pp

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'tests'))
from test_quilting import brute_cut


def oracle():
    rng = np.random.default_rng(32)
    cases = []
    for _ in range(12):
        errors = rng.integers(0, 100, (5,4))
        for top,left in ((0,2),(2,0),(2,2),(1,3),(3,2)):
            _, cut = pp.boundary(errors, top, left)
            expected = brute_cut(errors, top, left)
            assert expected == cut['ssd']
            cases.append({'top':top, 'left':left, 'error':errors.tolist(),
                          'exhaustive':expected, 'dp':cut['ssd']})
    return cases


def png_hash(path):
    with Image.open(path) as image:
        image.load()
        return pp.identity(np.array(image.convert('RGB')))['rgb_sha256']


def check_bundle(name, temporary):
    project = ROOT/'examples'/name
    source = ROOT/'samples'/f'{name}.png'
    trace = json.loads((project/'trace.json').read_text())
    args = [arg for key,value in trace['settings'].items() for arg in ('--'+key,str(value))]
    cmd = [sys.executable, str(ROOT/'patch_parlor.py')]
    repeated = temporary/name
    replayed = temporary/f'{name}.png'
    subprocess.run(cmd + ['make', str(source), str(repeated), *args], check=True, capture_output=True)
    subprocess.run(cmd + ['replay', str(source), str(project/'trace.json'), str(replayed)],
                   check=True, capture_output=True)
    pairs = {}
    for art in ('quilt','naive','seams'):
        saved = png_hash(project/(art+'.png'))
        assert saved == png_hash(repeated/(art+'.png'))
        pairs[art] = saved
    assert pairs['quilt'] == png_hash(replayed)
    assert (project/'trace.json').read_bytes() == (repeated/'trace.json').read_bytes()
    return {'seed':trace['settings']['seed'], 'reopened_and_regenerated_rgb':pairs,
            'replayed_rgb':png_hash(replayed),
            'matching_trace_sha256':hashlib.sha256((project/'trace.json').read_bytes()).hexdigest(),
            'placements':len(trace['placements']), 'quilt_junctions':trace['quilt'],
            'naive_junctions':trace['naive']}


def main():
    cases = oracle()
    with tempfile.TemporaryDirectory() as name:
        studies = {s:check_bundle(s,Path(name)) for s in ('gravel','grass','brick')}
    print(json.dumps({'environment':{'python':platform.python_version(), 'Pillow':PIL.__version__,
                                     'numpy':np.__version__}, 'V0':cases,'V1':studies}, indent=2))


if __name__ == '__main__':
    main()
