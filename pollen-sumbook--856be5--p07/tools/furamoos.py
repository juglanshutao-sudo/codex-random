"""Rebuild or verify the Füramoos example from the pinned authors' workbook."""
import argparse
import csv
import hashlib
import re
import sys
import tempfile
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from pollen import Ledger, SCHEMA, fmt, publish

SOURCE = BASE/'sources/kern-2021-mmc1.xlsx'
SHA256 = '57f8beb37e55058a167f808c42a41ea662871f6434351ede2ad109ac41217056'
# Column P preserves the metadata spelling in the archive; here the taxon follows the paper.
TAXA = dict(zip('FGHIJKMNOP', ['Picea','Pinus','Alnus','Betula','Fagus','Quercus',
                                'Castanea','Juglans','Cerealia','Plantaginaceae']))
NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'


def sheets():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SHA256:
        raise ValueError('unexpected workbook checksum')
    with ZipFile(SOURCE) as z:
        strings = [''.join(si.itertext()) for si in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        result = []
        for number in (1, 2):
            records = {}
            root = ET.fromstring(z.read(f'xl/worksheets/sheet{number}.xml'))
            for row in root.iter(NS+'row'):
                cells = {}
                for cell in row.iter(NS+'c'):
                    value = cell.findtext(NS+'v')
                    if value:
                        col = re.sub('[0-9]', '', cell.attrib['r'])
                        cells[col] = strings[int(value)] if cell.get('t') == 's' else value
                if cells.get('B', '').startswith('FU-'):
                    key = cells['B'], Fraction(cells['C'])
                    if key in records:
                        raise ValueError(f'duplicate source key {key}')
                    records[key] = row.get('r'), cells
            result.append(records)
        if result[0].keys() != result[1].keys():
            raise ValueError('worksheet sample/depth mismatch')
        return result


def write_table(path, header, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def build(dest, raw):
    tables = {k: [] for k in SCHEMA}
    tables['batches.csv'] = [['Lund-1031',20848]]
    for col, taxon in TAXA.items():
        include = col in ('F', 'G')
        tables['policy.csv'].append([taxon, int(include),
            'Picea + Pinus comparison subset' if include else 'Outside two-genus comparison subset'])
    for (sid, depth), (line, cells) in raw.items():
        tables['preparations.csv'].append([sid,sid,'FU-2017',fmt(depth),'','Lund-1031',1])
        scope = f'raw-row-{line}'
        tables['scopes.csv'].append([sid,scope,'published aggregate','','',cells['Q']])
        for col, taxon in TAXA.items():
            tables['counts.csv'].append([sid,scope,taxon,fmt(Fraction(cells[col]))])
    for filename, rows in tables.items():
        write_table(dest/filename, SCHEMA[filename].split(','), rows)


def verify(dest, raw, published):
    book = Ledger(BASE/'examples/furamoos')
    records, matches, tested = [], 0, 0
    tolerance = Fraction(1, 10**9)
    for (sid, depth), (line, d) in raw.items():
        pctline, p = published[(sid, depth)]
        estimate = next(profile[0][6] for profile, audit in book.compute(sid) if audit[4] == 'Picea')
        picea, pinus = Fraction(p['F']), Fraction(p['G'])
        ref = 100 * picea / (picea + pinus) if picea + pinus else None
        delta = abs(Fraction(estimate)-ref) if estimate and ref is not None else None
        match = 'undefined' if delta is None else 'match' if delta < tolerance else 'different'
        matches += match == 'match'
        tested += delta is not None
        records.append([sid,fmt(depth),line,pctline,d['F'],d['G'],p['F'],p['G'],estimate,fmt(ref),fmt(delta),match])
    write_table(dest/'public-crosscheck.csv',
        'sample_id,depth_cm,raw_row,percent_row,Picea_n,Pinus_n,Picea_published_pct,Pinus_published_pct,Picea_subset_computed_pct,Picea_subset_published_pct,absolute_difference_pp,status'.split(','),records)
    print(f'{len(raw)} sample/depth pairs; {tested} comparable; {matches} match; '
          f'{tested-matches} differ; {len(raw)-tested} undefined (tolerance 1e-9 percentage points)')
    for row in records[:7]:
        print(row[0],row[8],row[9],row[-1])
    # AP ratio estimates an implied sum, distinct from two held-out genus counts.
    first = ('FU-1', Fraction(12))
    _, d = raw[first]
    _, p = published[first]
    implied = 100 * Fraction(d['E']) / Fraction(p['E'])
    for col in ('F', 'G'):
        recalculated = 100 * Fraction(d[col]) / implied
        assert abs(recalculated - Fraction(p[col])) < tolerance
        print(f'FU-1 implied AP-based full sum ~{float(implied):.6f}; '
              f'{TAXA[col]} held-out published % {float(Fraction(p[col])):.9f}; calculated {float(recalculated):.9f}')
    assert len(raw) == 144 and records[0][-1] == 'match' and matches > 0 and tested > matches


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation', choices=['build','verify'])
    p.add_argument('new_directory', type=Path)
    args = p.parse_args()
    raw, percentages = sheets()
    if args.operation == 'build':
        publish(args.new_directory, lambda dest: build(dest, raw))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            build(Path(tmp), raw)
            for filename in SCHEMA:
                if (Path(tmp)/filename).read_bytes() != (BASE/'examples/furamoos'/filename).read_bytes():
                    raise ValueError(f'example differs from source: {filename}')
        publish(args.new_directory, lambda dest: verify(dest, raw, percentages))


if __name__ == '__main__':
    main()
