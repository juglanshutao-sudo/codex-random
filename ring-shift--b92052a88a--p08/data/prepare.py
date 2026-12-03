"""Rebuild the measured CSV and the separate labelled perturbation from raw excerpts."""
import argparse
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = "CORT-S-190"
OMITTED = 1925


def prepare(destination):
    destination.mkdir(parents=True, exist_ok=True)
    records = []
    for path in sorted((HERE / 'raw').glob('*.tsv')):
        with path.open() as source:
            for row in csv.DictReader(source, delimiter='\t'):
                width = row['TRW [1/100 mm]']
                if width.strip():
                    records.append((path.stem, int(row['Age [a AD/CE]']), width))
    records.sort()
    for filename in ('measured.csv', 'injected.csv'):
        with (destination / filename).open('w', newline='') as out:
            writer = csv.writer(out, lineterminator='\n')
            writer.writerow(('core', 'year', 'width'))
            for core, year, width in records:
                if filename == 'injected.csv' and core == TARGET:
                    if year == OMITTED:
                        continue
                    year -= int(year > OMITTED)
                writer.writerow((core, year, width))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    prepare(parser.parse_args().destination)
