"""按站匹配层面并计算古地磁地层校正。只使用 Python 标准库。"""
import argparse
import csv
import math
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

EPS = 1e-12
DIRECTION = ('sample', 'site', 'geo_dec', 'geo_inc')
BED = ('site', 'dip_direction', 'dip')
SAMPLES = (*DIRECTION, 'geo_status', 'dip_direction', 'dip', 'strat_dec', 'strat_inc', 'strat_status')
STATIONS = ('site', 'n', 'dip_direction', 'dip', 'geo_dec', 'geo_inc', 'geo_R', 'geo_status',
            'strat_dec', 'strat_inc', 'strat_R', 'strat_status', 'mean_shift_deg')


def vector(dec, inc):
    angle, tilt = map(math.radians, (dec, inc))
    return (math.cos(tilt) * math.cos(angle), math.cos(tilt) * math.sin(angle), math.sin(tilt))


def rotate(v, az, dip):
    """北、东、下右手系。绕右手走向轴旋转 −dip。"""
    strike = math.radians(az - 90)
    a, b = math.cos(strike), math.sin(strike)
    x, y, z = v
    # Rodrigues' rotation formula. Use 2 sin²(theta/2) for 1-cos(theta).
    theta = -math.radians(dip)
    s, c = math.sin(theta), math.cos(theta)
    parallel = 2 * math.sin(theta / 2) ** 2 * (a*x + b*y)
    return (c*x + s*b*z + a*parallel,
            c*y - s*a*z + b*parallel,
            c*z + s*(a*y - b*x))


def bearing(value):
    return f'{round(value % 360, 8) % 360:.8f}'


def number(value):
    return f'{value:.12g}' if value else '0'


def direction(v, n=1):
    x, y, z = v
    length = math.hypot(x, y, z)
    if length <= n * EPS:
        return ('', '', '0', 'cancelled')
    flat = math.hypot(x, y)
    if flat <= EPS * length:
        return ('', '90' if z > 0 else '-90', number(length), 'vertical')
    return (bearing(math.degrees(math.atan2(y, x))),
            number(math.degrees(math.atan2(z, flat))), number(length), 'ok')


def angular_distance(first, second):
    x, y, z = first
    a, b, c = second
    cross = math.hypot(y*c-z*b, z*a-x*c, x*b-y*a)
    return math.degrees(math.atan2(cross, math.fsum((a*x, b*y, c*z))))


def records(path, columns):
    with path.open('r', encoding='utf-8-sig', newline='') as handle:
        reader = csv.reader(handle, strict=True)
        header = next(reader, [])
        if sorted(header) != sorted(columns):
            raise ValueError(f'{path}: 需要且仅接受字段 {",".join(columns)}；读到 {header!r}')
        count = 0
        try:
            for row in reader:
                if not row:
                    continue
                where = f'{path}:{reader.line_num}'
                values = [v.strip() for v in row]
                if len(values) != len(columns) or not all(values):
                    raise ValueError(f'{where}: 字段数有误或存在空值')
                count += 1
                yield where, dict(zip(header, values))
        except csv.Error as exc:
            raise ValueError(f'{path}:{reader.line_num}: {exc}') from exc
        if not count:
            raise ValueError(f'{path}: 没有数据行')


def angle(row, field, lo, hi, where):
    try:
        value = float(row[field])
    except ValueError:
        value = math.nan
    if not lo <= value <= hi:
        raise ValueError(f'{where}: {field}={row[field]!r}，需要 {lo} 到 {hi} 度的有限数')
    return value % 360 if hi == 360 else value


def calculate(directions, bedding):
    beds = {}
    for where, row in records(bedding, BED):
        site = row['site']
        if site in beds:
            raise ValueError(f'{where}: 层面站号重复 {site!r}')
        beds[site] = (angle(row, 'dip_direction', 0, 360, where), angle(row, 'dip', 0, 90, where))

    samples, seen = [], set()
    groups = defaultdict(list)
    for where, row in records(directions, DIRECTION):
        site, sample = row['site'], row['sample']
        if sample in seen:
            raise ValueError(f'{where}: 样本号重复 {sample!r}')
        if site not in beds:
            raise ValueError(f'{where}: 站号 {site!r} 缺少层面')
        seen.add(sample)
        az, dip = beds[site]
        v = vector(angle(row, 'geo_dec', 0, 360, where), angle(row, 'geo_inc', -90, 90, where))
        corrected = rotate(v, az, dip)
        gd, gi, _, gs = direction(v)
        sd, si, _, ss = direction(corrected)
        samples.append((sample, site, gd, gi, gs, number(az), number(dip), sd, si, ss))
        groups[site].append((v, corrected))

    stations = []
    for site, pairs in sorted(groups.items()):
        n = len(pairs)
        totals = [tuple(map(math.fsum, zip(*vectors))) for vectors in zip(*pairs)]
        geo, strat = [direction(v, n) for v in totals]
        shift = '' if 'cancelled' in (geo[3], strat[3]) else number(angular_distance(*totals))
        az, dip = beds[site]
        stations.append((site, n, number(az), number(dip), *geo, *strat, shift))
    return samples, stations, sorted(beds.keys() - groups.keys())


def save(path, columns, rows):
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow(columns)
        writer.writerows(rows)


def run(directions, bedding, out):
    if out.exists() or out.is_symlink():
        raise ValueError(f'输出路径已经存在 {out}；请指定一个新目录')
    samples, stations, unused = calculate(directions, bedding)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / 'tables'
        stage.mkdir()
        save(stage / 'samples.csv', SAMPLES, samples)
        save(stage / 'stations.csv', STATIONS, stations)
        stage.rename(out)
    if unused:
        print(f'未匹配方向的层面站号：{", ".join(unused)}', file=sys.stderr)
    return len(samples), len(stations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directions', type=Path, help='样本地理方向 CSV')
    parser.add_argument('bedding', type=Path, help='逐站层面 CSV')
    parser.add_argument('out', type=Path, help='新输出目录')
    args = parser.parse_args()
    try:
        n, count = run(args.directions, args.bedding, args.out)
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f'错误：{exc}\n')
    print(f'{n} 个样本，{count} 个站。两张 CSV 已写入 {args.out}')


if __name__ == '__main__':
    main()
