"""Reconcile the licensed original grouped measurements with the single-sherd register."""
import csv
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'examples/claverham'
def read(name):
    with (root/name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

groups = read('source-extract.csv')
catalogue = {r['id']:r for r in read('sherds.csv')}
singles = [r for r in groups if r['Count'] == '1']
assert len(catalogue) == len(singles)
for r in singles:
    converted = catalogue[f"ADS-{int(r['source_row']):02d}"]
    for source, output in [('Context','context'),('Fabric','fabric'),('Form_generic','form'),('EVEs','rim_percent')]:
        assert r[source] == converted[output]
total, count, weight, singles_pct = (sum(int(r[k]) for r in records)
    for k, records in [('EVEs',groups), ('Count',groups), ('Weight',groups), ('EVEs',singles)])
assert (total, count, weight, singles_pct) == (92, 14, 580, 39)
print(json.dumps(dict(archive_rows=len(groups), sherds_in_rows=count, grams=weight,
                      published_eve=0.92, recalculated_eve=total/100,
                      single_sherds=len(singles), individual_register_eve=singles_pct/100)))
