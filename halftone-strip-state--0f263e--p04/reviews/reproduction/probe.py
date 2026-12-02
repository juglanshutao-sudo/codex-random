"""Run from a freshly extracted P04 project after 'study --out my-study'."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image


def smooth(image):
    """Explicit separable convolution, half-sample symmetric padding."""
    xs = np.arange(-8, 9)
    w = np.exp(-xs**2 / 8)
    w /= w.sum()
    for axis in [0, 1]:
        padded = np.pad(image, [(8, 8) if i == axis else (0, 0) for i in [0, 1]], mode='symmetric')
        windows = np.lib.stride_tricks.sliding_window_view(padded, len(w), axis=axis)
        image = np.einsum('ijk,k->ij', windows, w)
    return image


def audit():
    with np.load('my-study/rasters.npz') as raw, open('my-study/measurements.csv') as f:
        rmse_err = bias_err = 0.0
        for r in csv.DictReader(f):
            label, height, phase, mode = r['target'], int(r['strip']), int(r['phase']), r['mode']
            src = raw['src_'+label]
            h, w = src.shape
            full = np.unpackbits(raw['full_'+label], axis=1, count=w)
            bits = np.unpackbits(raw[f'{label}_{height}_{phase}_{mode}'], axis=1, count=w)
            assert int(r['unequal_pixels']) == int(np.count_nonzero(full != bits))
            delta = bits - src / 255
            filtered = smooth(delta)
            centers = [s for s in range(phase or height, h, height) if 8 <= s < h-8]
            band = np.concatenate([filtered[s:s+4, 8:-8] for s in centers])
            rmse_err = max(rmse_err, abs(np.sqrt(np.mean(band**2)) - float(r['seam_rmse'])))
            bias_err = max(bias_err, abs(delta.mean() - float(r['signed_mean'])))
    print(f'160 raster cells: max RMSE disagreement {rmse_err:.2g}; max mean disagreement {bias_err:.2g}')
    assert rmse_err < 1e-14 and bias_err < 1e-14


def resume_alias():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        im = tmp/'source.png'
        cp = tmp/'checkpoint.json'
        data = np.tile(np.arange(23, dtype='uint8') * 11, (35, 1))
        Image.fromarray(data).save(im)
        cli = [sys.executable, '-B', 'strip_lab.py', 'part', str(im)]
        subprocess.run(cli + ['--until','17','--state-out',str(cp),'--out',str(tmp/'a.png')],
                       capture_output=True, check=True)
        before = cp.read_bytes()
        r = subprocess.run(cli + ['--resume',str(cp),'--out',str(cp)], capture_output=True)
        print(f'resume/output alias: exit={r.returncode} checkpoint_preserved={cp.read_bytes()==before} '
              f'png_signature={cp.read_bytes().startswith(bytes.fromhex("89504e47"))}')


if __name__ == '__main__':
    audit()
    resume_alias()
