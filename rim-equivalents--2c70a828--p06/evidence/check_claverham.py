"""Rebuild the Claverham selection from the deposited CSV and compare two publications."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'examples/claverham'
UPSTREAM = 'WESTM_2023_22_Pottery_detailed.csv'
TABLE_B1_FABRICS = {'CAL','LS','GW1','GW2','GW3','GW4','OXM','DOR BB1','SOW BB1','LEZ SA2'}

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def totals(records):
    return dict(rows=len(records), sherds=sum(int(r['Count']) for r in records),
                grams=sum(int(r['Weight']) for r in records),
                rim_percentage_points=sum(int(r['EVEs'] or 0) for r in records))

def reconcile(path):
    source = read(path)
    for i, row in enumerate(source, 2):
        row['source_row'] = str(i)
    roman = [r for r in source if r['Date']=='Roman']
    prehistoric = [r for r in source if r['Date']=='Late Prehistoric']
    period = roman + prehistoric
    positive = [r for r in roman if int(r['EVEs'] or 0)>0]
    singles = [r for r in positive if int(r['Count'])==1]
    extract = read(ROOT/'source-extract.csv')
    fields = ('source_row','Context','Fabric','Form_generic','Count','Weight','EVEs')
    if extract != [{k:r[k] for k in fields} for r in positive]:
        raise ValueError('Archive filter differs from source-extract.csv (rows, order or values)')
    expected = [dict(id=f"ADS-{int(r['source_row']):02d}", context=r['Context'], fabric=r['Fabric'],
                     form=r['Form_generic'], part='rim', rim_percent=r['EVEs'],
                     source="ADS 3077554 CSV row "+r['source_row']) for r in singles]
    if read(ROOT/'sherds.csv') != expected:
        raise ValueError('Single-sherd register differs from the archive projection')
    unmatched = [r for r in period if r['Fabric'] not in TABLE_B1_FABRICS]
    return dict(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                source_all_dates=totals(source), source_roman=totals(roman),
                source_late_prehistoric=totals(prehistoric), source_two_dates=totals(period),
                appendix_b_text=dict(sherds=48,grams=1116,rim_percentage_points=92),
                source_minus_appendix=dict(sherds=totals(period)['sherds']-48,grams=totals(period)['grams']-1116),
                archive_rows_with_fabric_absent_from_table_b1=[
                    {k:r[k] for k in ('source_row','Context','Fabric','Count','Weight','EVEs')} for r in unmatched],
                source_roman_positive=totals(positive), source_positive_single_sherds=totals(singles),
                selected_rows=[int(r['source_row']) for r in singles],
                excluded_multi_sherd_rows=[int(r['source_row']) for r in positive if int(r['Count'])>1])

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive_csv', nargs='?', type=Path, default=ROOT/UPSTREAM)
    args = parser.parse_args()
    try:
        result = reconcile(args.archive_csv)
    except (OSError, KeyError, ValueError, csv.Error) as exc:
        parser.exit(2, f'claverham: {exc}\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))
