"""Decode each published pair, check raw totals and replay the public CLI."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image
from PIL import __version__ as pil_version

root = Path(__file__).resolve().parent
print(f'Python {sys.version.split()[0]}, NumPy {np.__version__}, Pillow {pil_version}')
for plate in sorted((root/'plates').iterdir()):
    recipe = json.loads((plate/'recipe.json').read_text())
    with tempfile.TemporaryDirectory() as out:
        args = [sys.executable, str(root/'emulsion.py'), '--output', out]
        for key in ('lat','lon','start','days','seed','facing','fov','top','width','scene','weather'):
            args.extend(['--'+key,str(recipe[key])])
        subprocess.run(args,check=True,capture_output=True)
        for path in plate.iterdir():
            if (Path(out)/path.name).read_bytes() != path.read_bytes():
                raise ValueError(f'Replay mismatch in {path}')
    with Image.open(plate/'positive.png') as pos, Image.open(plate/'negative.png') as neg:
        pos.load()
        neg.load()
        if not np.array_equal(255-np.asarray(neg), np.asarray(pos)):
            raise ValueError(f'Inversion failed for {plate}')
        size = pos.size
    with (plate/'daily.csv').open() as f:
        rows = list(csv.DictReader(f))
    with np.load(plate/'exposure.npz') as data:
        raw = data['minutes']
        total = raw.sum(dtype=np.float64)
        if np.any(raw[data['occluded']] != 0):
            raise ValueError(f'occlusion leak in {plate}')
    if abs(total-sum(float(r['effective_min']) for r in rows)) > .002:
        raise ValueError(f'energy ledger mismatch in {plate}')
    print(f'{plate.name} {size} days={len(rows)} effective_min={total:.3f} pixels_lit={np.count_nonzero(raw)} byte_replay=OK inverse=OK occlusion=OK')

import reading
with tempfile.TemporaryDirectory() as out:
    reading.make(Path(out))
    for name in ('reading-print.jpg','sightings.csv'):
        if (Path(out)/name).read_bytes() != (root/'evidence/v3'/name).read_bytes():
            raise ValueError(f'Annotated print replay mismatch: {name}')
    print('reading print + six sky coordinates byte_replay=OK')
