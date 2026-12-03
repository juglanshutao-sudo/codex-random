"""Prepare the licensed field input with rawpy (an optional dependency)."""
import argparse
import hashlib
from pathlib import Path

import numpy as np
import rawpy
import tifffile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('nef', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
if hashlib.sha256(args.nef.read_bytes()).hexdigest() != 'fe3ab721a372c5455915bfba7d97f435f687092b9d49b825845c808550a44137':
    parser.error('expected PIXLS.US 10-1.NEF')
with rawpy.imread(str(args.nef)) as raw:
    rgb = raw.postprocess(half_size=True, gamma=(1, 1), no_auto_bright=True,
                          use_camera_wb=False, use_auto_wb=False, user_wb=[1, 1, 1, 1],
                          output_color=rawpy.ColorSpace.raw, output_bps=16)
# Average linear samples before any density transform; discard incomplete blocks.
h, w = rgb.shape[:2]
s = 4
out = np.rint(rgb[:h//s*s, :w//s*s].reshape(h//s, s, w//s, s, 3).mean(axis=(1, 3))).astype('uint16')
tifffile.imwrite(args.output, out, photometric='rgb', metadata=None, compression='deflate')
print(f'{w}x{h} -> {out.shape[1]}x{out.shape[0]} linear camera RGB')
