"""按站表指定的标本名复算站方向，并量化单样本删去、替换及统一方位偏移的影响。"""
import argparse
import csv
import math
import sys
from pathlib import Path

from audit_examples import SAMPLE_COUNTS, circular_error
from untilt import angular_distance, direction, vector

RAW = Path(__file__).resolve().parent/'data/jan_mayen/raw'
SUMMARY = ('site','n','different_directions','sample_gap_deg','specimen_gap_deg','specimen_D','specimen_I','specimen_R',
           'uniform_yaw_deg','gap_after_yaw_deg','R_diff_after_yaw','best_omit_gap_deg','best_omit_sample')
MEMBERS = ('site','rank','sample','specimen','sample_source_line','specimen_source_line','site_source_line',
           'sample_D','specimen_D','sample_I','specimen_I','D_sample_minus_spec','unit_gap_deg',
           'omit_gap_deg','replace_gap_deg','replace_gain_deg')


def read_table(name, raw, mapping):
    with (raw/f'{name}.txt').open() as handle:
        handle.readline()
        rows = list(csv.DictReader(handle, delimiter='\t'))
    for line, row in enumerate(rows, 3):
        row['source_line'] = mapping[name,line]
    return rows


def total(vectors):
    return tuple(map(math.fsum, zip(*vectors)))


def signed(degrees):
    return (degrees+180) % 360 - 180


def coord(row):
    return vector(float(row['dir_dec']), float(row['dir_inc']))


def display(value):
    return f'{value:.8f}' if isinstance(value,float) else value


def traces(raw):
    with (raw/'source_rows.csv').open() as handle:
        mapping = {(r['table'], int(r['excerpt_line'])): int(r['upstream_line']) for r in csv.DictReader(handle)}
    sites = read_table('sites',raw,mapping)
    samples = read_table('samples',raw,mapping)
    specs = read_table('specimens',raw,mapping)
    by_specimen = {r['specimen']:r for r in specs}
    if len(by_specimen) != len(specs):
        raise ValueError('标本方向记录重复')
    sample_lookup = {}
    for r in samples:
        if r['dir_comp_name']=='A' and r['dir_tilt_correction']=='0' and r['result_quality']=='g':
            key = (r['site'], r['sample'])
            if key in sample_lookup:
                raise ValueError(f'重复样本方向 {key}')
            sample_lookup[key] = r
    summaries, members = [], []
    for s in sites:
        site = s['site']
        ids = s['specimens'].split(':')
        if len(ids) != int(s['dir_n_samples']) or len(set(ids)) != len(ids):
            raise ValueError(f'{site}: 站表成员数目或标识有误')
        pairs = []
        for name in ids:
            spec = by_specimen[name]
            sam = sample_lookup[site,spec['sample']]
            if (sam['specimens'] != name or spec['dir_comp'] != 'A' or
                    spec['dir_tilt_correction'] != '0' or spec['result_quality'] != 'g'):
                raise ValueError(f'{site}/{name}: 样本对应关系、坐标或质量有误')
            pairs.append((sam,spec))
        a, b = [[coord(r) for r in rows] for rows in zip(*pairs)]
        sv, tv = total(a),total(b)
        sd, si, sr, _ = direction(sv)
        td, ti, tr, _ = direction(tv)
        published = coord(s)
        gap = angular_distance(sv, published)
        specimen_gap = angular_distance(tv, published)
        if (circular_error(td,s['dir_dec'])>.050001 or abs(float(ti)-float(s['dir_inc']))>.050001
                or abs(float(tr)-float(s['dir_r']))>.000050001):
            raise ValueError(f'{site}: 站表指定标本的均值与站表舍入精度不符')
        yaw = signed(float(s['dir_dec'])-float(sd))
        after_yaw = vector(float(sd)+yaw,float(si))
        ranked = []
        for j,(sam,spec) in enumerate(pairs):
            omitted = total(a[:j] + a[j+1:])
            replaced = total(a[:j] + [b[j]] + a[j+1:])
            replace_gap = angular_distance(replaced,published)
            ranked.append(dict(site=site,sample=sam['sample'],specimen=spec['specimen'],
                sample_source_line=sam['source_line'],specimen_source_line=spec['source_line'],site_source_line=s['source_line'],
                sample_D=sam['dir_dec'],specimen_D=spec['dir_dec'],sample_I=sam['dir_inc'],specimen_I=spec['dir_inc'],
                D_sample_minus_spec=signed(float(sam['dir_dec'])-float(spec['dir_dec'])),
                unit_gap_deg=angular_distance(a[j],b[j]),omit_gap_deg=angular_distance(omitted,published),
                replace_gap_deg=replace_gap,replace_gain_deg=gap-replace_gap))
        ranked.sort(key=lambda r:(-r['replace_gain_deg'], r['sample']))
        for rank,r in enumerate(ranked,1):
            r['rank'] = rank
        best = min(ranked, key=lambda r:r['omit_gap_deg'])
        summaries.append((site,len(ids),sum(r['unit_gap_deg']>1e-8 for r in ranked),gap,specimen_gap,
            float(td),float(ti),float(tr),yaw,angular_distance(after_yaw,published),float(sr)-float(s['dir_r']),
            best['omit_gap_deg'],best['sample']))
        members.extend(tuple(r[c] for c in MEMBERS) for r in ranked)
    if {row[0]:row[1] for row in summaries} != SAMPLE_COUNTS:
        raise ValueError('六站成员清单不完整')
    return summaries, members


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--members',action='store_true',help='显示每个样本和标本的来源与单行敏感性')
    args = parser.parse_args()
    summaries, members = traces(RAW)
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(MEMBERS if args.members else SUMMARY)
    for row in members if args.members else summaries:
        writer.writerow([display(v) for v in row])


if __name__=='__main__':
    main()
