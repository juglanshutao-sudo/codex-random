"""Replay the independent V1 report through the public CLI; inspect results."""
import csv
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cases = root/'tests/review-cases'
with tempfile.TemporaryDirectory() as tmp:
    for table in ('cross', 'huge'):
        out = Path(tmp)/table
        run = subprocess.run([sys.executable, str(root/'locate.py'), str(cases/'routes.csv'),
                              str(cases/f'{table}.csv'), str(out)], capture_output=True, text=True, check=True)
        features = json.loads((out/'events.geojson').read_text())['features']
        with (out/'issues.csv').open() as stream:
            issues = {row['event_id']: row['status'] for row in csv.DictReader(stream)}
        if table == 'cross':
            assert len(features) == 1 and features[0]['id'] == 'at'
            xy = features[0]['geometry']['coordinates']
            assert math.isclose(xy[0], 0.1) and xy[1] == 0
            assert [trace['part'] for trace in features[0]['properties']['source_spans']] == ['A','B']
            assert issues == {'different':'ambiguous_parts'}
        else:
            assert [f['id'] for f in features] == ['ordinary','final']
            assert issues == {'bad':'invalid_event'}
        print(table, run.stdout.strip(), [f['id'] for f in features], issues)
