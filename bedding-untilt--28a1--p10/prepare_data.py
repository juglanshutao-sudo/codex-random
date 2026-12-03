"""从随附的上游原文重建 CSV；参数为输出根目录。"""
import argparse
import csv
from pathlib import Path

from untilt import BED, DIRECTION, save

DATA = Path(__file__).resolve().parent / 'data'


def prepare(root):
    field, example = root / 'jan_mayen', root / 'pmagpy'
    field.mkdir(parents=True, exist_ok=True)
    example.mkdir(parents=True, exist_ok=True)
    with (DATA/'jan_mayen/raw/samples.txt').open() as file:
        next(file)
        samples = list(csv.DictReader(file, delimiter='\t'))
    directions = [(r['sample'], r['site'], r['dir_dec'], r['dir_inc']) for r in samples
                  if r['result_quality'] == 'g' and r['dir_comp_name'] == 'A'
                  and r['dir_tilt_correction'] == '0']
    beds = sorted({(r['site'], r['bed_dip_direction'], r['bed_dip']) for r in samples
                   if r['bed_dip_direction'] and r['bed_dip']})
    if len({v[0] for v in beds}) != len(beds):
        raise ValueError('同站多组层面，请回到样本级复核')
    save(field/'directions.csv', DIRECTION, directions)
    save(field/'bedding.csv', BED, beds)
    with (DATA/'jan_mayen/raw/sites.txt').open() as file:
        next(file)
        stations = list(csv.DictReader(file, delimiter='\t'))
    cols = ('site','dir_n_samples','dir_dec','dir_inc','dir_r')
    save(field/'published.csv', cols, [tuple(row[c] for c in cols) for row in stations])

    directions, beds = [], {}
    for i, row in enumerate((DATA/'pmagpy/di_tilt_example.dat').read_text().splitlines(), 1):
        dec, inc, az, dip = row.split()
        # Upstream includes no sample IDs or site IDs; these keys are reproducible labels.
        site = f'BED-{az}-{dip}'
        directions.append((f'row-{i:03}', site, dec, inc))
        beds[site] = (site, az, dip)
    save(example/'directions.csv', DIRECTION, directions)
    save(example/'bedding.csv', BED, beds.values())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    prepare(parser.parse_args().out)
