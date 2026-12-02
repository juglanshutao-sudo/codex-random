"""Offline two-filter image compiler. See README for calibration and units."""
import argparse
import csv
import json
import shutil
from contextlib import contextmanager
from pathlib import Path
from tempfile import mkdtemp

import numpy as np
from PIL import Image, PngImagePlugin
from solver import decode, encode, solve
from calibration import estimate, parse_readings, write_chart
from contracts import validate_png, validate_settings

PRESETS = {
    'ideal': [[1, 0, 0], [0, .5, .5]],
    'leaky': [[.92, .065, .015], [.06, .68, .26]],
}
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
        validate_png(path,im,'L')
        return np.array(im)


def pair(a, b):
    red, cyan = read_gray(a), read_gray(b)
    if red.shape != cyan.shape:
        raise ValueError(f'target dimensions differ: {a} and {b}')
    return red, cyan


def check_settings(settings):
    validate_settings(settings)
    return np.array(settings['matrix'],dtype=float), decode(settings['rgb_low']), decode(settings['rgb_high'])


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


def chart(args):
    with fresh_directory(args.output) as stage:
        write_chart(stage)
    print(f'{args.output}: eight display patches and a blank meter readings sheet')


def calibrate(args):
    settings=json.loads((args.project/'folio.json').read_text(encoding='utf-8'))
    validate_settings(settings)
    red,cyan=pair(args.project/'red.png',args.project/'cyan.png')
    readings=parse_readings(args.readings)
    diagnostic=estimate(readings,args.kind,args.source,args.tolerance)
    with fresh_directory(args.output) as stage:
        write_json(stage/'calibration.json',diagnostic)
        shutil.copyfile(args.readings,stage/'readings.csv')
        if diagnostic['status']=='accepted':
            settings['matrix']=[row['row'] for row in diagnostic['filters']]
            settings['profile_source']=f'{args.kind} / {args.source}'
            validate_settings(settings)
            write_json(stage/'folio.json',settings)
            save_png(stage/'red.png',red)
            save_png(stage/'cyan.png',cyan)
    if diagnostic['status']=='rejected':
        failed=', '.join(diagnostic['failed_checks'])
        raise ValueError(f'held-out tolerance exceeded for {failed}; see {args.output}/calibration.json')
    print(f'{args.output}: accepted {len(diagnostic["held_out"])} held-out patches; {args.kind} readings')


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
    patch=commands.add_parser('chart',help='generate small-area sRGB patches and a measurement CSV')
    patch.add_argument('output',type=Path)
    fit=commands.add_parser('calibrate',help='derive a project response from patch readings and check held-out patches')
    fit.add_argument('project',type=Path)
    fit.add_argument('readings',type=Path)
    fit.add_argument('output',type=Path)
    fit.add_argument('--kind',choices=['measured','simulated'],required=True)
    fit.add_argument('--source',required=True,help='identify device, filter, meter and conditions')
    fit.add_argument('--tolerance',type=float,default=.02,help='maximum absolute held-out error (default 0.02)')
    args=parser.parse_args()
    try:
        {'new':new,'render':render,'chart':chart,'calibrate':calibrate}[args.command](args)
    except (OSError, ValueError, TypeError, Image.DecompressionBombError) as error:
        parser.exit(2, f'Filter Folio: {error}\n')


if __name__ == '__main__':
    main()
