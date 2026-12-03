"""Cross-check known geometric controls and score validation without claiming a paper trial."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from press_trial import METRICS,validate_scores
from registration import Pair

works=json.loads(Path('input/nights.json').read_text())['works'][:3]
for item in works:
    p=Pair(Path('plates')/f'{item["id"]}-pair.pdf',item['strokes'])
    assert not p.measure(.3,0,100)
    assert p.measure(.3,.2,100)
    assert 'hem' in p.measure(0,0,99.65)
    assert 'hem-return' in p.measure(0,0,100.38)
print('Three prints cleared 0.30 mm translation and identified the expected hem under scale error.')

with Path('trial/digital-bias.csv').open() as file:
    for row in csv.DictReader(file):
        miss=float(row['digital_outside_mm2'])
        assert (miss>0)==row['cell'].startswith('C')
print('Final die: 12 nominally contained cells, six biased controls with protruding edges.')

with Path('trial/empty-readings.csv').open() as file:
    rows=list(csv.DictReader(file))
assert len(rows)==54 and validate_scores(Path('trial/empty-readings.csv'))==0
# Synthetic values only exercise parsing, never written into the physical observation sheet.
with TemporaryDirectory() as folder:
    dest=Path(folder)/'test-only.csv'
    trial=dict(rows[0],paper_name='TEST',tool_load='TEST')
    trial.update(dict.fromkeys(METRICS,'2'))
    for bad in (False,True):
        if bad:
            trial[METRICS[0]]='5'
        with dest.open('w') as f:
            writer=csv.DictWriter(f,fieldnames=trial)
            writer.writeheader()
            writer.writerow(trial)
        try:
            count=validate_scores(dest)
        except ValueError:
            assert bad
        else:
            assert not bad and count==1
print('Physical template empty; parser exercised with one synthetic valid row and one rejected score.')
