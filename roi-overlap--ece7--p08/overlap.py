"""Export and inspect a traceable label raster from a 2D ImageJ ROI set."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import shutil
import tempfile
import zipfile
import zlib

from geometry import membership_runs, row_spans
from roi_reader import read_regions
from sheet import append_runs, lookup, write_header


def analyze(path, width, height, out, sampling="center"):
    if sampling not in ("center", "imagej"):
        raise ValueError("unknown sampling policy")
    if min(width, height) < 1 or width * height > 200_000_000:
        raise ValueError('canvas must contain 1 to 200,000,000 pixels')
    if out.exists() or out.is_symlink():
        raise ValueError(f'output already exists: {out}')
    regions = read_regions(path)
    bounds = [r.bounds for r in regions]
    entering, leaving = defaultdict(list), defaultdict(list)
    for i, (left, top, right, bottom) in enumerate(bounds, 1):
        first, stop = max(0, top), min(height, bottom)
        if first < stop and left < width and right > 0:
            entering[first].append(i)
            leaving[stop].append(i)
    ids = {(): 0}
    pixels = Counter()
    active = set()
    # A private sibling directory keeps partial files out of the requested path.
    tmp = Path(tempfile.mkdtemp(prefix='.roi-sheet-', dir=out.parent))
    try:
        with (tmp / 'labels.tif').open('wb') as file:
            write_header(file, width, height)
            for y in range(height):
                active.difference_update(leaving.pop(y, ()))
                active.update(entering.pop(y, ()))
                spans = []
                for i in active:
                    region = regions[i - 1]
                    if region.kind == 'rectangle':
                        left, _, right, _ = bounds[i - 1]
                        spans.append((i, max(0, left), min(width, right)))
                    else:
                        spans.extend((i, lo, hi) for lo, hi in row_spans(region.points, y, width, sampling))
                row = []
                for lo, hi, members in membership_runs(spans, width):
                    label = ids.setdefault(members, len(ids))
                    if label > 65535:
                        raise ValueError('16-bit sheet exceeds 65535 non-background labels')
                    pixels[label] += hi - lo
                    row.append((hi - lo, label))
                append_runs(file, row)
        labels = []
        totals, solo, depth = Counter(), Counter(), Counter()
        for members, label in ids.items():
            count = pixels[label]
            labels.append(dict(label=label, sources=members, pixels=count))
            if count:
                depth[len(members)] += count
            for i in members:
                totals[i] += count
                if len(members) == 1:
                    solo[i] += count
        sources = [dict(id=i, member=r.member, name=r.name, type=r.kind,
                        bounds=bounds[i-1], roi_version=r.version, sha256=r.digest,
                        pixels=totals[i], exclusive=solo[i], shared=totals[i] - solo[i])
                   for i, r in enumerate(regions, 1)]
        result = dict(format='roi-overlap/1', input=path.name,
                      canvas=[width, height], plane=regions[0].plane,
                      sampling=('pixel-center; even-odd; left inclusive, right exclusive' if sampling == 'center'
                                else 'ImageJ integer polygon mask; left exclusive, right inclusive'), depth=depth,
                      covered=width * height - pixels[0],
                      overlapping=sum(n for d, n in depth.items() if d >= 2),
                      sources=sources, labels=labels)
        (tmp / 'report.json').write_text(json.dumps(result, indent=2, ensure_ascii=False)
                                         + '\n', encoding='utf-8')
        # Another successful writer creates a nonempty directory. rename will fail
        # if it wins the race, preserving its complete report.
        os.rename(tmp, out)
        return result
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)


def probe(out, x, y):
    report = json.loads((out / 'report.json').read_text(encoding='utf-8'))
    if report['format'] != 'roi-overlap/1':
        raise ValueError('unsupported report format')
    with (out / 'labels.tif').open('rb') as file:
        label = lookup(file, *report['canvas'], x, y)
    if label >= len(report['labels']) or report['labels'][label]['label'] != label:
        raise ValueError('unrecognized label in TIFF')
    members = report['labels'][label]['sources']
    return dict(x=x, y=y, label=label, sources=[report['sources'][i-1] for i in members])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    render = commands.add_parser('render', help='export labels.tif and report.json')
    render.add_argument('input', type=Path)
    render.add_argument('width', type=int)
    render.add_argument('height', type=int)
    render.add_argument('output', type=Path, help='new output directory')
    render.add_argument('--sampling', choices=('center','imagej'), default='center')
    inspect = commands.add_parser('probe', help='read sources covering one output pixel')
    inspect.add_argument('output', type=Path)
    inspect.add_argument('x', type=int)
    inspect.add_argument('y', type=int)
    args = parser.parse_args()
    try:
        if args.action == 'probe':
            print(json.dumps(probe(args.output, args.x, args.y), indent=2, ensure_ascii=False))
        else:
            result = analyze(args.input, args.width, args.height, args.output, args.sampling)
            print(f"{len(result['sources'])} ROIs | {result['covered']} covered pixels | "
                  f"{result['overlapping']} multiply covered pixels | {args.output}")
    except (ValueError, OSError, RuntimeError, zipfile.BadZipFile, zlib.error, KeyError, IndexError) as error:
        parser.exit(2, f'error: {error}\n')


if __name__ == '__main__':
    main()
