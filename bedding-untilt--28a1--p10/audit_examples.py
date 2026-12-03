"""对已钉住的 PmagPy、Jan Mayen 示例复算；偏离登记结果时退出 1。"""
import argparse
import csv
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from untilt import angular_distance, run, vector

DATA = Path(__file__).resolve().parent / 'data'
# Recorded independently for the two sample-table means that differ from the site table.
INSPECT_SEPARATIONS = {'jm009': 4.54712, 'jm021': 19.51928}
SAMPLE_COUNTS = {'jm009': 8, 'jm013': 8, 'jm015': 6, 'jm017': 7, 'jm021': 8, 'jm023': 5}


def table(path):
    with path.open() as handle:
        return list(csv.DictReader(handle))


def circular_error(value, expected):
    return abs((float(value) - float(expected) + 180) % 360 - 180)


def check_rotation(out, data):
    refs = (data/'pmagpy/di_tilt.out').read_text().splitlines()
    got = table(out/'pmagpy/samples.csv')
    if len(refs) != 80 or len(got) != 80:
        raise ValueError(f'PmagPy 应有 80 条，参考表 {len(refs)}，计算表 {len(got)}')
    errors, faults = [], []
    for line, (row, ref) in enumerate(zip(got, refs), 1):
        d, i = map(float, ref.split())
        if not (0 <= d <= 360 and -90 <= i <= 90):
            raise ValueError(f'di_tilt.out:{line} 非法参考方向 {ref!r}')
        error = max(circular_error(row['strat_dec'], d), abs(float(row['strat_inc'])-i))
        errors.append(error)
        if row['sample'] != f'row-{line:03}' or error > .050001:
            faults.append(f"di_tilt.out:{line} {row['sample']} 分量最大误差 {error:.8f}°")
    print(f'PmagPy rows={len(errors)} at_half_of_last_digit={sum(e <= .050001 for e in errors)} max_component_error_deg={max(errors):.8f}')
    return faults


def check_stations(out, data):
    published_rows = table(data/'jan_mayen/published.csv')
    reference = {r['site']: r for r in published_rows}
    with (data/'jan_mayen/raw/sites.txt').open() as handle:
        next(handle)
        source = {r['site']:r for r in csv.DictReader(handle,delimiter='\t')}
    got = table(out/'jan_mayen/stations.csv')
    keys = set(SAMPLE_COUNTS)
    if (len(published_rows) != len(keys) or set(reference) != keys or
            len(got) != len(keys) or {r['site'] for r in got} != keys):
        raise ValueError('Jan Mayen 应含完整的六个具名站，每站一条参考和一条结果')
    faults = []
    print('site,n,calc_D,ref_D,calc_I,ref_I,calc_R,ref_R,separation_deg,status')
    for row in got:
        site = row['site']
        r = reference[site]
        original = source[site]
        for field in ('dir_n_samples', 'dir_dec', 'dir_inc', 'dir_r'):
            if float(r[field]) != float(original[field]):
                faults.append(f'{site} 参考列 {field} 与固定版原始站表不一致')
        n, d, i, length = int(row['n']), float(row['geo_dec']), float(row['geo_inc']), float(row['geo_R'])
        rd, ri, rr = float(r['dir_dec']), float(r['dir_inc']), float(r['dir_r'])
        if not (0 <= rd <= 360 and -90 <= ri <= 90 and 0 <= rr <= n):
            raise ValueError(f'{site} 非法参考方向或 R')
        dist = angular_distance(vector(d, i), vector(rd, ri))
        dn = n == int(r['dir_n_samples']) == SAMPLE_COUNTS[site]
        agrees = (dn and circular_error(d, rd) <= .050001 and
                  abs(i-ri) <= .050001 and abs(length-rr) <= .000050001)
        status = 'match' if agrees else 'inspect'
        print(f'{site},{n},{d:.6f},{rd},{i:.6f},{ri},{length:.7f},{rr},{dist:.5f},{status}')
        known_inspect = site in INSPECT_SEPARATIONS
        if not dn or (agrees == known_inspect):
            faults.append(f'{site} 样本数或已登记的差异类别改变，当前 n={n}, {status}')
        if known_inspect and not math.isclose(dist, INSPECT_SEPARATIONS[site], abs_tol=.00001):
            faults.append(f'{site} 已登记的球面差异改变，当前 {dist:.5f}°')
    return faults


def audit(out, data=DATA):
    for name in ['pmagpy', 'jan_mayen']:
        run(data/name/'directions.csv', data/name/'bedding.csv', out/name)
    faults = check_rotation(out, data) + check_stations(out, data)
    if faults:
        raise ValueError('\n'.join(faults))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=DATA, help='固定版示例的数据根目录')
    args = parser.parse_args()
    try:
        with TemporaryDirectory() as tmp:
            audit(Path(tmp), args.data)
    except (ValueError, OSError, csv.Error, KeyError) as exc:
        parser.exit(1, f'审计未通过：{exc}\n')


if __name__ == '__main__':
    main()
