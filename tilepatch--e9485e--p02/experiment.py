"""Emit deterministic paired measurements; no network or dependencies for synthetic runs."""
import argparse
import csv
import hashlib
import json
import random
import statistics
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import zlib

from tilepatch import Archive, encode, words, METHODS, HEADER, U32

SEEDS = (11,23,37,53,71)
RATES = (0.001,0.01,0.05)
W, H = 117,91


def field(seed, rate, noise=False):
    rng = random.Random(seed)
    if noise:
        return [[rng.randrange(65536) for x in range(W)] for y in range(H)]
    # Linear interpolation between random heights on an eight-sample lattice.
    anchors = [[rng.randrange(-200,201) for _ in range(W//8+2)] for _ in range(H//8+2)]
    impulses = random.Random(seed+78001)
    rows = []
    for y in range(H):
        row = []
        for x in range(W):
            i,u = divmod(x,8)
            j,v = divmod(y,8)
            a = (8-u)*anchors[j][i] + u*anchors[j][i+1]
            b = (8-u)*anchors[j+1][i] + u*anchors[j+1][i+1]
            value = 18000 + 11*x + 3*y + ((8-v)*a+v*b)//64 + rng.randrange(-2,3)
            draw, replacement = impulses.random(), impulses.randrange(65536)
            row.append(replacement if draw < rate else value)
        rows.append(row)
    return rows


def observed_dem():
    from importlib.util import find_spec
    import numpy as np
    spec = find_spec('matplotlib')
    if not spec:
        raise ValueError('install Matplotlib to use --with-dem')
    path = Path(spec.origin).parent/'mpl-data/sample_data/jacksboro_fault_dem.npz'
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != 'd493f50a33e82a4420494c54d1fca1539d177bdc27ab190bc5fe6e92f62fb637':
        raise ValueError('installed Jacksboro NPZ differs from protocol sample')
    with np.load(path, allow_pickle=False) as d:
        return d['elevation'].tolist()


def cases(with_dem):
    for seed in SEEDS:
        for rate in RATES:
            yield 'primary', seed, rate, 32, field(seed,rate), False
        yield 'clean', seed, 0, 32, field(seed,0), False
        yield 'uniform', seed, 1, 32, field(seed,0,True), False
    for edge in (8,16,32,64):
        yield 'tile_sweep', 37, 0.01, edge, field(37,0.01), False
    if with_dem:
        yield 'Jacksboro', 0, 0, 32, observed_dem(), True


def write_rows(path, rows):
    with path.open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def require_equal(actual, expected, operation):
    if actual != expected:
        raise ValueError(f"{operation} did not reproduce the source samples")


def measure(out, with_dem=False):
    out.mkdir(parents=True,exist_ok=True)
    metrics, reads, ratios = [], [], []
    with TemporaryDirectory() as tmp:
        file = Path(tmp)/'trial.tpa'
        for group, seed, rate, tile, grid, signed in cases(with_dem):
            width, height = len(grid[0]),len(grid)
            raw = words([v & 65535 for row in grid for v in row])
            tag = dict(group=group,seed=seed,pulse=rate,tile=tile,width=width,height=height)
            windows = [('corner',(0,0,1,1)),('interior',(13,9,20,15)),
                       ('across32',(29,30,37,39)),('far_edge',(width-9,height-11,width,height))]
            sizes = {}
            for method in (*METHODS, 'whole_zlib'):
                if method == 'whole_zlib':
                    chunk = zlib.compress(raw,6)
                    header = HEADER.pack(b'TPW1',width,height,0,int(signed))
                    whole = header + U32.pack(zlib.crc32(header+chunk)) + chunk
                    file.write_bytes(whole)
                    with file.open('rb',buffering=0) as f:
                        incoming=f.read()
                    require_equal(zlib.decompress(incoming[HEADER.size+4:]), raw, "whole stream")
                    for label, rect in windows:
                        x0,y0,x1,y1 = rect
                        # Each cold request must get through at least the requested rows.
                        # This baseline's API only implements whole-stream decompression.
                        with file.open('rb',buffering=0) as f:
                            full = f.read()
                        values=zlib.decompress(full[HEADER.size+4:])
                        gathered=b''.join(values[2*(y*width+x0):2*(y*width+x1)] for y in range(y0,y1))
                        expected = words([v & 65535 for row in grid[y0:y1] for v in row[x0:x1]])
                        require_equal(gathered, expected, "whole stream window")
                        reads.append(dict(**tag,method=method,window=label,tiles_read=1,
                                          metadata_bytes=HEADER.size+4,bytes_read=len(full)))
                else:
                    archive = encode(grid,tile,signed,method)
                    file.write_bytes(archive)
                    with file.open('rb',buffering=0) as f:
                        require_equal(Archive(f).read(), grid, "full tile archive")
                    for label, rect in windows:
                        x0,y0,x1,y1 = rect
                        with file.open('rb',buffering=0) as f:
                            a=Archive(f)
                            require_equal(a.read(*rect), [r[x0:x1] for r in grid[y0:y1]], "tile window")
                        reads.append(dict(**tag,method=method,window=label,tiles_read=a.tiles_read,
                                          metadata_bytes=a.start,bytes_read=a.bytes_read))
                sizes[method]=file.stat().st_size
                metrics.append(dict(**tag,method=method,archive_bytes=sizes[method],
                                    input_sha256=hashlib.sha256(raw).hexdigest()))
            if group == 'primary':
                ratios.append(1-sizes['tilepatch']/sizes['zlib'])
    result = {'primary_pairs':len(ratios),'median_saving':statistics.median(ratios),
              'min_saving':min(ratios),'max_saving':max(ratios),
              'h1_supported':statistics.median(ratios)>=0.1,
              'archive_trials':len(metrics),'cold_window_trials':len(reads),
              'zlib_runtime':zlib.ZLIB_RUNTIME_VERSION}
    write_rows(out/'sizes.csv',metrics)
    write_rows(out/'reads.csv',reads)
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--with-dem',action='store_true')
    a = parser.parse_args()
    print(json.dumps(measure(a.out,a.with_dem),indent=2))
