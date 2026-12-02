"""Minimal fixed-layout risk experiment, deliberately independent of production parsing."""
import json
from fractions import Fraction
from pathlib import Path

source = Path(__file__).resolve().parents[1] / 'examples/three-records.edf'
onsets = []
with source.open('rb') as stream:
    for record in range(3):
        stream.seek(1280 + record * 126 + 8)
        timestamp, empty, _ = stream.read(64).split(b'\x14', 2)
        assert empty == b''
        onsets.append(Fraction(timestamp.decode('ascii')))
assert onsets == [Fraction(1, 8), Fraction(9, 8), Fraction(41, 8)]
gaps = [b - (a + 1) for a, b in zip(onsets, onsets[1:])]
assert gaps == [0, 3]
print(json.dumps({'onsets_s': list(map(str, onsets)), 'adjacent_gaps_s': list(map(str, gaps)),
                  'third_record_flat_s': '17/8', 'third_record_observed_s': str(onsets[2])}, indent=2))
