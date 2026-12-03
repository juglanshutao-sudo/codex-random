"""Print the default edition, test silhouettes and intentionally cover only a temp PDF."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
P = HERE.parents[4] / 'last-market-print--ad33--p10'
def run(*args):
    result = subprocess.run([sys.executable, '-B', str(P/'print.py'), *map(str,args)], capture_output=True, text=True)
    return {'exit':result.returncode,'stdout':result.stdout.strip(),'stderr':result.stderr.strip()}
def page_levels(path):
    with fitz.open(path) as d:
        px = d[0].get_pixmap(colorspace=fitz.csGRAY)
        return np.unique(np.frombuffer(px.samples, np.uint8)).size
pal = json.loads((P/'inks.json').read_text())
paper = list(bytes.fromhex(pal['paper'][1:]))
first = None
differences = []
for i in range(1,5):
    rgb = np.asarray(Image.open(P/'edition'/'impressions'/f'{i}.png'))
    inked = np.any(rgb != paper, axis=2)
    if first is None: first = inked.copy()
    differences.append(int(np.count_nonzero(first != inked)))
with tempfile.TemporaryDirectory() as t:
    edition = Path(t)/'edition'
    normal = run('render','--scale',1,'--out',edition)
    path = edition/'last-market.pdf'
    before = page_levels(path)
    with fitz.open(path) as d:
        d[0].draw_rect(d[0].rect, fill=(1,1,1), color=(1,1,1),overlay=True)
        d.saveIncr()
    after = page_levels(path)
    corrupt = run('verify','--out',edition)
    print(json.dumps({'released_verification':run('verify','--out',P/'edition'),'ink_silhouette_xor_vs_pull_1':differences,'mini_render':normal,'mini_visible_gray_levels_before':before,'mini_visible_gray_levels_after_white_overlay':after,'mini_verify_after_overlay':corrupt},indent=2,ensure_ascii=False))
