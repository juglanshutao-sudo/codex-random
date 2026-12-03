"""Replay an analyst's import, alternative pollen sum, export and audit."""
import csv
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]

def run(*args):
    return subprocess.check_output([sys.executable,str(ROOT/'pollen.py'),*map(str,args)], text=True)

with TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    run('import', ROOT/'examples/core', tmp/'saved')
    run('export', tmp/'saved', tmp/'profile')
    run('export', tmp/'saved', tmp/'with-sedges', '--policy', ROOT/'examples/core/with-sedges.csv')
    print('POLLEN SUMBOOK  /  训练岩芯 · Pinus 分层核算')
    with (tmp/'profile/profile.csv').open() as src:
        rows = [r for r in csv.DictReader(src) if r['taxon']=='Pinus']
    print('深度 cm  制样  百分比 %  浓度 grains/cm³   备注')
    for pct, conc in zip(rows[::2], rows[1::2]):
        notes = ', '.join(r['status'] for r in (pct,conc) if r['status']!='ok')
        print(f"{pct['depth_cm']:>6}   {pct['prep_id']:>2}   {pct['value'] or '—':>7}   {conc['value'] or '—':>13}   {notes}")
    for d in ('profile','with-sedges'):
        trace = json.loads(run('trace', tmp/d/'inputs','A','Pinus'))
        a, (pct, conc) = trace['audit'], trace['profile']
        print(f"{d}: {a['target_count']} / {a['pollen_sum']} × 100 = {pct['value']}% | "
              f"{a['target_count']} / {a['observed_markers']} × {a['added_markers']} / {a['volume_cm3']} = {conc['value']} grains/cm³")
    p = json.loads(run('trace',ROOT/'examples/furamoos','FU-1','Picea'))
    print(f"Füramoos 12 cm · FU-1 · Picea / (Picea + Pinus) = {p['profile'][0]['value']}%")
    print(f"marker count {p['audit']['observed_markers']}, batch {p['audit']['batch_id']}, concentration: {p['profile'][1]['status']}")
