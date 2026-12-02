"""Verify the independently authored MNE issue #13429 synthetic fixture, without exporting text."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

source = Path(sys.argv[1])
digest = hashlib.sha256(source.read_bytes()).hexdigest()
expected = '256e44ac3905a7567e342db2b2e4067fbb10fb895064df083727bcfccec6c749'
if digest != expected:
    sys.exit('Fixture SHA-256 mismatch. Use basic_EDF_D.txt from issue #13429.')
cli = Path(__file__).resolve().parents[1] / 'islands.py'


def run(command, *args):
    return subprocess.check_output([sys.executable, cli, command, source, *args], text=True)


summary = json.loads(run('summary'))
spans = list(csv.DictReader(io.StringIO(run('spans'))))
assert [(r['kind'], r['start_s'], r['end_s_exclusive']) for r in spans] == [
    ('recorded', '0', '2'), ('gap', '2', '3'), ('recorded', '3', '5')]
assert summary['records'] == 4 and summary['named_annotations'] == 4
maps = []
for signal in ('0', '1'):
    rows = list(csv.DictReader(io.StringIO(run('alignment', signal))))
    assert [r['onset_s'] for r in rows] == ['0.5', '1', '3.5', '4.5']
    assert [r['clock_sample'] for r in rows] == ['50', '100', '250', '350']
    assert [r['packed_sample'] for r in rows] == ['50', '100', '350', '']
    for row in rows:
        back = json.loads(run('sample', signal, row['clock_sample']))
        assert back['elapsed_s'] == row['onset_s']
    maps.append(rows)
print(json.dumps({'fixture_sha256': digest, 'internal_gap': spans[1],
                  'signal_event_maps': maps,
                  'observed_event_channel_pairs': 8, 'matching_pairs': 4,
                  'different_sample_pairs': 2, 'outside_packed_timeline_pairs': 2},
                 indent=2))
