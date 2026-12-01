"""Independent integer-clock feasibility experiment, before browser/audio work."""
from fractions import Fraction
import json

motif = [0, 2, 3, 5, 7, 8, 10, 12, 14]
parts = ('AAAAAAABB', 'AABBAAABB', 'ABABABABB', 'AABBBBBBB')
records = []
for bpm in (90, 113):
    step = Fraction(22050 * 60, bpm * 4)
    total = round(80 * step)
    for bar, part in enumerate(parts):
        slots = [round(step * (16 + bar * 16 + i)) for i in motif]
        a = [s for s, owner in zip(slots, part) if owner == 'A']
        b = [s for s, owner in zip(slots, part) if owner == 'B']
        assert not set(a).intersection(b) and sorted(a + b) == slots
        records.append(dict(bpm=bpm, bar=bar+1, a=a, b=b, frames=total))
    assert abs(total - step * 80) <= Fraction(1,2)
print(json.dumps(records, indent=2))
