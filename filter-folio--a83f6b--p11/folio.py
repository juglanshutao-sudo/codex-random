"""Offline two-filter image compiler. See README for calibration and units."""
import argparse
import csv
import json
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import mkdtemp

import numpy as np
from PIL import Image, PngImagePlugin
from solver import decode, encode, solve

PRESETS = {
    'ideal': [[1, 0, 0], [0, .5, .5]],
    'leaky': [[.92, .065, .015], [.06, .68, .26]],
}
LIMIT = 4_194_304
VIEWS = ('red', 'cyan')


def save_png(path, pixels):
    metadata = PngImagePlugin.PngInfo()
    metadata.add(b'sRGB', b'\0')
    Image.fromarray(pixels).save(path, pnginfo=metadata)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n',
                    encoding='utf-8')


@contextmanager
def fresh_directory(destination):
    if destination.exists() or destination.is_symlink():
        raise ValueError(f'output already exists: {destination}')
    stage = Path(mkdtemp(prefix='.filter-folio-', dir=destination.parent))
    try:
        yield stage
        if destination.exists() or destination.is_symlink():
            raise ValueError(f'output appeared during rendering: {destination}')
        stage.rename(destination)
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def read_gray(path):
    with Image.open(path) as im:
        if im.width * im.height > LIMIT:
            raise ValueError(f'{path}: input exceeds {LIMIT} pixels')
        if (im.format != 'PNG' or im.mode != 'L' or getattr(im, 'n_frames', 1) != 1
                or 'transparency' in im.info or 'icc_profile' in im.info):
            raise ValueError(f'{path}: use a single opaque 8-bit sRGB grayscale PNG without ICC')
        return np.array(im)


def pair(a, b):
    red, cyan = read_gray(a), read_gray(b)
    if red.shape != cyan.shape:
        raise ValueError(f'target dimensions differ: {a} and {b}')
    return red, cyan


def check_settings(settings):
    if not isinstance(settings, dict) or settings.get('version') != 1:
        raise ValueError('folio.json: expected version 1')
    matrix = np.asarray(settings.get('matrix'), dtype=float)
    if matrix.shape != (2,3) or not np.isfinite(matrix).all() or np.any(matrix < 0):
        raise ValueError('matrix: expected two finite nonnegative RGB rows')
    if not np.allclose(matrix.sum(axis=1), 1, atol=1e-9, rtol=0):
        raise ValueError('matrix: normalize each filter row to sum to 1')
    bounds = np.asarray([settings.get('rgb_low'),settings.get('rgb_high')])
    if (bounds.shape != (2,3) or bounds.dtype.kind not in 'iu' or np.any(bounds < 0)
            or np.any(bounds > 255) or np.any(bounds[0] > bounds[1])):
        raise ValueError('rgb_low/rgb_high: use ordered integer RGB bounds within 0..255')
    if not isinstance(settings.get('profile_source'), str) or not settings['profile_source'].strip():
        raise ValueError('profile_source: describe the origin of the filter coefficients')
    return matrix, decode(bounds[0]), decode(bounds[1])


def new(args):
    red, cyan = pair(args.red, args.cyan)
    settings = dict(version=1, profile_source='Simulated / '+args.preset,
                    matrix=PRESETS[args.preset], rgb_low=[0,0,0], rgb_high=[255,255,255])
    with fresh_directory(args.project) as stage:
        write_json(stage/'folio.json', settings)
        save_png(stage/'red.png',red)
        save_png(stage/'cyan.png',cyan)
    print(f'Created {args.project}; edit folio.json to adjust calibration and bounds.')


def stats(errors, counts):
    weights = counts/counts.sum()
    return dict(mae=float(weights @ np.abs(errors)), rmse=float(np.sqrt(weights @ errors**2)),
                max_abs=float(np.max(np.abs(errors))), fraction_over_002=float(weights @ (np.abs(errors)>.02)))


def residual_map(errors):
    # Linear diverging map: charcoal at zero, coral for bright, aqua for dark.
    zero = np.array([28,31,41])
    end = np.where(errors[:,None] >= 0, [251,96,66], [38,207,202])
    mag = np.minimum(np.abs(errors)/.15, 1)[:,None]
    return np.floor(zero*(1-mag) + end*mag + .5).astype('uint8')


def render(args):
    settings = json.loads((args.project/'folio.json').read_text(encoding='utf-8'))
    matrix, low, high = check_settings(settings)
    red, cyan = pair(args.project/'red.png',args.project/'cyan.png')
    keys = (red.astype('uint16') << 8) | cyan
    unique, counts = np.unique(keys, return_counts=True)
    positions = np.searchsorted(unique,keys).astype('uint16')
    source = np.column_stack((unique >> 8, unique & 255))
    target = decode(source)
    rgb = np.vstack([solve(target[i:i+4096],matrix,low,high) for i in range(0,len(target),4096)])
    with fresh_directory(args.output) as stage:
        packed = encode(rgb)
        save_png(stage/'composite.png', packed[positions])
        with Image.open(stage/'composite.png') as reread:
            # Recover the unique colors from actual exported bytes for all proofs.
            first = np.zeros(len(unique),dtype=np.int64)
            first[positions.ravel()] = np.arange(keys.size)
            recovered = np.array(reread).reshape(-1,3)[first]
        observed = decode(recovered) @ matrix.T
        errors = observed - target
        report = dict(version=1, dimensions=[red.shape[1],red.shape[0]], unique_pairs=len(unique),
                      profile=settings, units='normalized linear light, predicted minus target',
                      heatmap='aqua negative, charcoal zero, coral positive; saturation at abs(error) >= 0.15',
                      views={})
        for j, view in enumerate(VIEWS):
            save_png(stage/f'{view}-proof.png', encode(observed[:,j])[positions])
            save_png(stage/f'{view}-error.png', residual_map(errors[:,j])[positions])
            report['views'][view] = stats(errors[:,j], counts)
        with (stage/'pairs.csv').open('w',newline='',encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['red_input','cyan_input','pixels','R','G','B','red_residual','cyan_residual'])
            writer.writerows([*s,int(n),*c,*e] for s,n,c,e in zip(source,counts,recovered,errors))
        write_json(stage/'report.json',report)
    print(f'{args.output}: {red.shape[1]} × {red.shape[0]}, {len(unique)} distinct target pairs')
    for name,values in report['views'].items():
        print(f'{name:>4}  RMSE {values["rmse"]:.6f}   max |error| {values["max_abs"]:.6f}')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    create=commands.add_parser('new',help='create a portable project with its own target images')
    for field in ('red','cyan','project'):
        create.add_argument(field,type=Path)
    create.add_argument('--preset',choices=PRESETS,default='leaky')
    run=commands.add_parser('render',help='reopen a project and write a fresh proof package')
    run.add_argument('project',type=Path)
    run.add_argument('output',type=Path)
    args=parser.parse_args()
    try:
        (new if args.command=='new' else render)(args)
    except (OSError, ValueError, TypeError, Image.DecompressionBombError) as error:
        parser.exit(2, f'Filter Folio: {error}\n')


if __name__ == '__main__':
    main()
