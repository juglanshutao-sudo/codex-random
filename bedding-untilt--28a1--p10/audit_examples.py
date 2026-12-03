"""逐行对照固定版 PmagPy 参考值和 Jan Mayen 站表。"""
import csv
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from untilt import angular_distance, run, vector

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'


def table(path):
    with path.open() as handle:
        return list(csv.DictReader(handle))


def circular_error(value, expected):
    return abs((float(value) - float(expected) + 180) % 360 - 180)


def audit(out):
    for name in ['pmagpy', 'jan_mayen']:
        run(DATA/name/'directions.csv', DATA/name/'bedding.csv', out/name)
    refs = (DATA/'pmagpy/di_tilt.out').read_text().splitlines()
    got = table(out/'pmagpy/samples.csv')
    if len(refs) != len(got):
        raise ValueError('PmagPy 行数不一致')
    errors = []
    for row, ref in zip(got, refs):
        d, i = map(float, ref.split())
        errors.append(max(circular_error(row['strat_dec'], d), abs(float(row['strat_inc'])-i)))
    print(f'PmagPy rows={len(errors)} at_half_of_last_digit={sum(e <= .050001 for e in errors)} max_component_error_deg={max(errors):.8f}')
    published = {r['site']: r for r in table(DATA/'jan_mayen/published.csv')}
    print('site,n,calc_D,ref_D,calc_I,ref_I,calc_R,ref_R,separation_deg,status')
    for row in table(out/'jan_mayen/stations.csv'):
        r = published[row['site']]
        n, d, i, length = int(row['n']), float(row['geo_dec']), float(row['geo_inc']), float(row['geo_R'])
        rd, ri, rr = float(r['dir_dec']), float(r['dir_inc']), float(r['dir_r'])
        dist = angular_distance(vector(d, i), vector(rd, ri))
        agrees = (n == int(r['dir_n_samples']) and circular_error(d, rd) <= .050001 and
                  abs(i-ri) <= .050001 and abs(length-rr) <= .000050001)
        print(f"{row['site']},{n},{d:.6f},{rd},{i:.6f},{ri},{length:.7f},{rr},{dist:.5f},{'match' if agrees else 'inspect'}")


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        audit(Path(tmp))
