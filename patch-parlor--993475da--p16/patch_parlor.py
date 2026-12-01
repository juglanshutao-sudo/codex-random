"""Sew pixel-exact photographic patches into larger RGB textures."""
import argparse
import hashlib
import json
import math
import os
import random
import shutil
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps


@dataclass(frozen=True)
class Settings:
    width: int = 480
    height: int = 320
    patch: int = 56
    overlap: int = 13
    candidates: int = 128
    tolerance: float = 0.10
    seed: int = 37

    def check(self, src):
        if self.width < 1 or self.height < 1:
            raise ValueError('width and height must be positive')
        if src.dtype != np.uint8 or src.ndim != 3 or src.shape[2] != 3:
            raise ValueError('source must be an 8-bit RGB array')
        if not (1 <= self.overlap < self.patch <= min(src.shape[:2])):
            raise ValueError('require 1 <= overlap < patch <= shortest source edge')
        if self.candidates < 1 or not math.isfinite(self.tolerance) or self.tolerance < 0:
            raise ValueError('candidates must be positive and tolerance finite and nonnegative')


def anchors(length, patch, overlap):
    """Stop immediately once the last patch covers the requested extent."""
    origin = 0
    yield origin
    while origin + patch < length:
        origin += patch - overlap
        yield origin


def placements(cfg):
    for y in anchors(cfg.height, cfg.patch, cfg.overlap):
        for x in anchors(cfg.width, cfg.patch, cfg.overlap):
            yield (x, y, min(cfg.width-x, cfg.patch), min(cfg.height-y, cfg.patch),
                   cfg.overlap if y else 0, cfg.overlap if x else 0)


def cost_to_edge(strip):
    """Suffix costs of paths advancing one row and at most one column."""
    costs = strip.astype(np.int64, copy=True)
    pointers = np.zeros(strip.shape, np.int8)
    limit = np.iinfo(np.int64).max
    for row in range(len(strip)-2, -1, -1):
        padded = np.pad(costs[row+1], (1, 1), constant_values=limit)
        neighbors = np.stack((padded[:-2], padded[1:-1], padded[2:]))
        moves = np.argmin(neighbors, axis=0)
        costs[row] += np.min(neighbors, axis=0)
        pointers[row] = moves - 1
    return costs, pointers


def walk(pointers, row, column):
    path = [column]
    for i in range(row, len(pointers)-1):
        column += int(pointers[i, column])
        path.append(column)
    return path


def mask_from_cut(shape, cut):
    """True selects incoming pixels. Both arms start on the join diagonal."""
    h, w = shape
    take = np.ones(shape, dtype=bool)
    k = cut['join']
    take[:k, :k] = False
    if cut['vertical']:
        take[k:, :] &= np.arange(w) >= np.asarray(cut['vertical'])[:, None]
    if cut['horizontal']:
        take[:, k:] &= np.arange(h)[:, None] >= np.asarray(cut['horizontal'])
    return take


def boundary(error, top, left):
    k = 0
    cost = 0
    vertical = []
    horizontal = []
    if left:
        vcost, vstep = cost_to_edge(error[:, :left])
    if top:
        hcost, hstep = cost_to_edge(error[:top].T)
    if left and top:
        diag = np.arange(min(top, left))
        combined = vcost[diag,diag] + hcost[diag,diag] - error[diag,diag]
        k = int(combined.argmin())
        cost = int(combined[k])
        vertical = walk(vstep, k, k)
        horizontal = walk(hstep, k, k)
    elif left:
        start = int(vcost[0].argmin())
        cost = int(vcost[0,start])
        vertical = walk(vstep, 0, start)
    elif top:
        start = int(hcost[0].argmin())
        cost = int(hcost[0,start])
        horizontal = walk(hstep, 0, start)
    cut = dict(join=k, vertical=vertical, horizontal=horizontal, ssd=cost)
    return mask_from_cut(error.shape, cut), cut


def scores(src, old, xs, ys, top, left):
    """Squared RGB errors over the union of both strips, including the corner once."""
    known = np.zeros(old.shape[:2], dtype=bool)
    known[:top, :] = True
    known[:, :left] = True
    rows, cols = np.nonzero(known)
    previous = old[rows, cols].astype(np.int32)
    result = np.zeros(len(xs), dtype=np.int64)
    # Bound the candidate-by-overlap working array, especially for wider patches.
    group = max(1, 200000 // max(1, len(rows)))
    for i in range(0, len(xs), group):
        j = min(len(xs), i+group)
        delta = src[ys[i:j,None]+rows, xs[i:j,None]+cols].astype(np.int32) - previous
        result[i:j] = np.sum(delta * delta, axis=(1,2), dtype=np.int64)
    return result


def identity(rgb):
    return {'width': rgb.shape[1], 'height': rgb.shape[0],
            'rgb_sha256': hashlib.sha256(rgb.tobytes()).hexdigest()}


def edge_masks(owners):
    return owners[:,1:] != owners[:,:-1], owners[1:] != owners[:-1]


def junction_stats(image, owners):
    """Mean absolute difference across final neighboring pixels with different owners."""
    lr, tb = edge_masks(owners)
    rgb = image.astype(np.int16)
    n = int(lr.sum() + tb.sum())
    error = int(np.abs(rgb[:,1:] - rgb[:,:-1])[lr].sum() +
                np.abs(rgb[1:] - rgb[:-1])[tb].sum())
    return {'junction_edges': n, 'junction_abs_rgb_sum': error,
            'mean_junction_rgb_jump': round(error/(3*n), 4) if n else None}


@dataclass
class Result:
    image: np.ndarray
    naive: np.ndarray
    owners: np.ndarray
    trace: dict


def quilt(src, cfg):
    cfg.check(src)
    canvas = np.zeros((cfg.height, cfg.width, 3), np.uint8)
    naive = np.zeros_like(canvas)
    owners = np.full((cfg.height, cfg.width), -1, np.int32)
    naive_owners = owners.copy()
    pools = random.Random(cfg.seed)
    choice = random.Random(f'Patch Parlor selection {cfg.seed}')
    steps = []
    for index, (x, y, w, h, top, left) in enumerate(placements(cfg)):
        old = canvas[y:y+h, x:x+w]
        # At a cropped output edge, every source origin fitting the visible patch is legal.
        nx, ny = src.shape[1]-w+1, src.shape[0]-h+1
        count = min(cfg.candidates, nx*ny) if top or left else 1
        pool = np.asarray(pools.sample(range(nx*ny), count), dtype=np.int64)
        ys, xs = np.divmod(pool, nx)
        totals = scores(src, old, xs, ys, top, left)
        best = int(totals.min())
        eligible = np.flatnonzero(totals <= best*(1+cfg.tolerance))
        sel = int(choice.choice(eligible))
        sx, sy = int(xs[sel]), int(ys[sel])
        incoming = src[sy:sy+h, sx:sx+w]
        delta = incoming.astype(np.int32) - old
        mask, cut = boundary(np.sum(delta*delta, axis=2), top, left)
        old[mask] = incoming[mask]
        owners[y:y+h, x:x+w][mask] = index
        bx, by = int(xs[0]), int(ys[0])
        naive[y:y+h, x:x+w] = src[by:by+h, bx:bx+w]
        naive_owners[y:y+h, x:x+w] = index
        steps.append(dict(xy=[x,y], size=[w,h], source_xy=[sx,sy], naive_xy=[bx,by],
                          candidates=count, eligible=len(eligible), best_ssd=best,
                          chosen_ssd=int(totals[sel]), cut=cut))
    trace = {'format': 'patch-parlor/1', 'source': identity(src), 'settings': asdict(cfg),
             'quilt': identity(canvas) | junction_stats(canvas, owners),
             'naive': identity(naive) | junction_stats(naive, naive_owners),
             'placements': steps}
    return Result(canvas, naive, owners, trace)


def replay(src, trace):
    if trace.get('format') != 'patch-parlor/1' or trace.get('source') != identity(src):
        raise ValueError('incompatible trace or source image')
    cfg = Settings(**trace['settings'])
    cfg.check(src)
    canvas = np.zeros((cfg.height, cfg.width, 3), np.uint8)
    for geometry, step in zip(placements(cfg), trace['placements'], strict=True):
        x, y, w, h, top, left = geometry
        sx, sy = step['source_xy']
        if step['xy'] != [x,y] or step['size'] != [w,h]:
            raise ValueError('trace contains an invalid placement geometry')
        if not (0 <= sx <= src.shape[1]-w and 0 <= sy <= src.shape[0]-h):
            raise ValueError('source patch outside image')
        cut = step['cut']
        k = cut['join']
        if not (0 <= k < max(1,min(top,left))):
            raise ValueError('invalid joint in trace')
        for path, length, bound in ((cut['vertical'],h,left),(cut['horizontal'],w,top)):
            if len(path) != (length-k if bound else 0) or any(
                    type(p) is not int or not 0 <= p < bound for p in path):
                raise ValueError('invalid path in trace')
            if (left and top and path[0] != k) or any(abs(a-b)>1 for a,b in zip(path,path[1:])):
                raise ValueError('disconnected path in trace')
        take = mask_from_cut((h,w), cut)
        canvas[y:y+h, x:x+w][take] = src[sy:sy+h, sx:sx+w][take]
    if identity(canvas)['rgb_sha256'] != trace['quilt']['rgb_sha256']:
        raise ValueError('replayed pixels differ from the trace digest')
    return canvas


def read_source(path):
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im)
        if 'A' in im.getbands() or 'transparency' in im.info:
            if im.convert('RGBA').getchannel('A').getextrema()[0] != 255:
                raise ValueError('source has transparency; flatten the sample onto a background first')
        return np.array(im.convert('RGB'))


def overlay(result):
    lr, tb = edge_masks(result.owners)
    mask = np.zeros_like(result.owners, dtype=bool)
    mask[:,1:] |= lr
    mask[1:] |= tb
    out = (0.74*result.image).astype(np.uint8)
    out[mask] = (255,192,63)
    return out


def save_bundle(directory, result):
    if directory.exists():
        raise ValueError(f'output directory already exists: {directory}')
    directory.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.quilt-', dir=directory.parent))
    try:
        for name, image in [('quilt', result.image),('naive',result.naive),('seams',overlay(result))]:
            Image.fromarray(image).save(stage/f'{name}.png')
        (stage/'trace.json').write_text(json.dumps(result.trace, separators=(',',':'))+'\n')
        os.rename(stage, directory)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    make = commands.add_parser('make', help='create a texture, baseline, seam map and trace')
    make.add_argument('source', type=Path)
    make.add_argument('directory', type=Path, help='new directory for the result')
    for key, value in asdict(Settings()).items():
        make.add_argument('--'+key, default=value, type=type(value),
                          help=f'{key} (default {value})')
    play = commands.add_parser('replay', help='rebuild an exact PNG from a trace and source')
    play.add_argument('source', type=Path)
    play.add_argument('trace', type=Path)
    play.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        src = read_source(args.source)
        if args.command == 'make':
            cfg = Settings(**{key: getattr(args,key) for key in asdict(Settings())})
            result = quilt(src, cfg)
            save_bundle(args.directory, result)
            print(f"{args.directory}/quilt.png  {result.trace['quilt']['rgb_sha256']}")
        else:
            rgb = replay(src, json.loads(args.trace.read_text()))
            with args.output.open('xb') as out:
                Image.fromarray(rgb).save(out, format='PNG')
            print(f'{args.output}  {identity(rgb)["rgb_sha256"]}')
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f'patch-parlor: {error}\n')


if __name__ == '__main__':
    main()
