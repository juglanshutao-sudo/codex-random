"""Four-neighbor kernel average misorientation for cubic SqrGrid ANG files."""
import argparse
import csv
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from math import isclose, isfinite
from pathlib import Path
import re
import tempfile

from rotations import bunge, disorientation

DIRECTIONS = (('left', -1, 0), ('right', 1, 0), ('up', 0, -1), ('down', 0, 1))
REASONS = ('included', 'outside', 'center_unindexed', 'neighbor_unindexed', 'different_phase', 'above_threshold')
TOL_DEG = 1e-10


@dataclass
class Pixel:
    x: float
    y: float
    phase: int
    orientation: tuple | None


@dataclass
class Scan:
    width: int
    height: int
    xstep: float
    ystep: float
    points: dict
    phases: dict
    digest: str


def number(value):
    result = float(value)
    if not isfinite(result):
        raise ValueError(f'non-finite number: {value}')
    return result


def record_header(fields, declarations, phase, key, value, line):
    """Compare repeated fields within their ANG scope and keep their source lines."""
    converters = {'GRID': str.casefold, 'XSTEP': number, 'YSTEP': number,
                  'NCOLS_ODD': int, 'NCOLS_EVEN': int, 'NROWS': int, 'SYMMETRY': int}
    convert = converters.get(key, str)
    try:
        normalized = convert(value)
    except ValueError as exc:
        raise ValueError(f'line {line}: invalid {key} value {value!r}') from exc
    scope = (phase, key)
    if scope in declarations:
        previous, previous_line = declarations[scope]
        if normalized != previous:
            location = 'global' if phase is None else f'phase {phase}'
            raise ValueError(f'line {line}: conflicting {location} {key}={value!r}; '
                             f'line {previous_line} declared {fields[key]!r}')
        return
    declarations[scope] = (normalized, line)
    fields[key] = str(normalized) if key == 'SYMMETRY' else value


def read_ang(path):
    content = path.read_bytes()
    headers, phases, records = {}, {}, []
    declarations = {}
    phase = None
    for lineno, line in enumerate(content.decode('utf-8-sig').splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if line.startswith('#'):
            match = re.match(r'#\s*(\w+)(?:\s*:\s*|\s+)(.+?)\s*$', line)
            if match:
                key, val = match.groups()
                key = key.upper()
                if key == 'PHASE':
                    phase = int(val)
                    if phase in phases:
                        raise ValueError(f'duplicate phase declaration {phase}')
                    phases[phase] = {}
                elif key in ('SYMMETRY', 'MATERIALNAME') and phase is not None:
                    record_header(phases[phase], declarations, phase, key, val, lineno)
                elif key in ('GRID', 'XSTEP', 'YSTEP', 'NCOLS_ODD', 'NCOLS_EVEN', 'NROWS'):
                    record_header(headers, declarations, None, key, val, lineno)
            continue
        fields = line.split()
        try:
            if len(fields) < 8:
                raise ValueError('expected at least 8 ANG columns')
            x, y, ci, phase_id = map(number, [fields[3], fields[4], fields[6], fields[7]])
            if not phase_id.is_integer() or phase_id < -1:
                raise ValueError('phase ID must be an integer >= -1')
            indexed = phase_id > 0 and ci != -1
            rotation = None
            if indexed:
                euler = list(map(number, fields[:3]))
                if not (0 <= euler[1] <= 3.14160):
                    raise ValueError('middle Euler angle must be in [0, pi] radians')
                rotation = bunge(*euler)
            records.append(Pixel(x, y, int(phase_id), rotation))
        except ValueError as exc:
            raise ValueError(f'line {lineno}: {exc}') from exc
    required = ('GRID','XSTEP','YSTEP','NCOLS_ODD','NCOLS_EVEN','NROWS')
    missing = set(required) - headers.keys()
    if missing:
        raise ValueError('missing header: ' + ', '.join(sorted(missing)))
    if headers['GRID'].casefold() != 'sqrgrid':
        raise ValueError('only SqrGrid is supported')
    width, even, height = (int(headers[k]) for k in required[3:])
    if width <= 0 or height <= 0 or even != width:
        raise ValueError('expected positive equal odd/even widths and positive height')
    dx, dy = number(headers['XSTEP']), number(headers['YSTEP'])
    if dx <= 0 or dy <= 0 or not isclose(dx, dy, rel_tol=1e-7):
        raise ValueError('expected equal positive steps for four equidistant neighbors')
    if len(records) != width*height:
        raise ValueError(f'expected {width*height} pixels, found {len(records)}')
    for p in records:
        if p.orientation is not None and phases.get(p.phase, {}).get('SYMMETRY') != '43':
            raise ValueError(f'indexed phase {p.phase} needs ANG symmetry 43 (proper group 432)')
    xmin, ymin = min(p.x for p in records), min(p.y for p in records)
    points = {}
    for p in records:
        u, v = (p.x-xmin)/dx, (p.y-ymin)/dy
        if not isfinite(u) or not isfinite(v):
            raise ValueError('unrepresentable grid coordinates')
        c, r = round(u), round(v)
        if not (0 <= c < width and 0 <= r < height and abs(u-c) <= 1e-4 and abs(v-r) <= 1e-4):
            raise ValueError(f'off-grid coordinate {(p.x, p.y)}')
        if (c, r) in points:
            raise ValueError(f'duplicate grid cell {(c, r)}')
        points[c, r] = p
    return Scan(width, height, dx, dy, points, phases, sha256(content).hexdigest())


def edges(scan, position, threshold):
    center = scan.points[position]
    col, row = position
    for direction, dc, dr in DIRECTIONS:
        c, r = col + dc, row + dr
        other = scan.points.get((c, r))
        angle = None
        if other is None:
            reason = 'outside'
        elif center.orientation is None:
            reason = 'center_unindexed'
        elif other.orientation is None:
            reason = 'neighbor_unindexed'
        elif center.phase != other.phase:
            reason = 'different_phase'
        else:
            angle = disorientation(center.orientation, other.orientation)
            reason = 'included' if angle <= threshold + TOL_DEG else 'above_threshold'
        yield dict(direction=direction, col=c, row=r, phase=other.phase if other else None,
                   angle_deg=angle, reason=reason)


def inspect(scan, col, row, threshold):
    if (col, row) not in scan.points:
        raise ValueError(f'pixel {(col,row)} outside {scan.width}x{scan.height} grid')
    p = scan.points[col, row]
    audit = list(edges(scan, (col, row), threshold))
    kept = [e['angle_deg'] for e in audit if e['reason'] == 'included']
    return dict(col=col,row=row,x=p.x,y=p.y,phase=p.phase,indexed=p.orientation is not None,
                valid_neighbors=len(kept),kam_deg=sum(kept)/len(kept) if kept else None,
                edges=audit)


def write_map(scan, path, threshold, requested):
    if path.exists():
        raise ValueError(f'output already exists: {path}; choose a new directory')
    path.parent.mkdir(parents=True, exist_ok=True)
    audits = [inspect(scan, *point, threshold) for point in requested]
    with tempfile.TemporaryDirectory(dir=path.parent) as stage:
        target = Path(stage)/'result'
        target.mkdir()
        pixels = bytearray()
        totals = Counter({key: 0 for key in REASONS})
        support = Counter()
        with (target/'points.csv').open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['col','row','x','y','phase','indexed','kam_deg','valid_neighbors',*REASONS[1:]])
            for row in range(scan.height):
                for col in range(scan.width):
                    point = inspect(scan, col, row, threshold)
                    counts = Counter(e['reason'] for e in point['edges'])
                    angle = point['kam_deg']
                    gray = 0 if angle is None else 1 + round(254*min(1,angle/threshold)) if threshold else 1
                    pixels.append(gray)
                    support[point['valid_neighbors']] += 1
                    totals.update(counts)
                    writer.writerow([col,row,point['x'],point['y'],point['phase'],int(point['indexed']),
                                     angle,point['valid_neighbors'],*[counts[k] for k in REASONS[1:]]])
        (target/'kam.pgm').write_bytes(f'P5\n{scan.width} {scan.height}\n255\n'.encode()+pixels)
        summary = dict(input_sha256=scan.digest,width=scan.width,height=scan.height,
                       xstep=scan.xstep,ystep=scan.ystep,phases=scan.phases,threshold_deg=threshold,
                       directed_edge_counts=totals,valid_neighbor_histogram=dict(sorted(support.items())))
        for name, value in [('summary.json',summary),('audit.json',audits)]:
            (target/name).write_text(json.dumps(value, indent=2, ensure_ascii=False)+'\n')
        target.rename(path)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='mode',required=True)
    for mode in ('inspect','map'):
        group = subs.add_parser(mode)
        group.add_argument('ang',type=Path)
        group.add_argument('--threshold',type=float,default=5,help='inclusive threshold in degrees (default 5)')
        if mode == 'inspect':
            group.add_argument('--at',nargs=2,metavar=('COL','ROW'),type=int,required=True)
        else:
            group.add_argument('--out',type=Path,required=True)
            group.add_argument('--at',nargs=2,metavar=('COL','ROW'),type=int,action='append',default=[])
    args = parser.parse_args()
    try:
        if not 0 <= args.threshold <= 180:
            raise ValueError('threshold must be in [0,180] degrees')
        scan = read_ang(args.ang)
        if args.mode == 'inspect':
            output = inspect(scan,*args.at,args.threshold)
        else:
            output = write_map(scan,args.out,args.threshold,args.at)
        print(json.dumps(output,indent=2,ensure_ascii=False))
    except (ValueError,OSError) as exc:
        parser.exit(2,f'{parser.prog}: {exc}\n')


if __name__ == '__main__':
    main()
