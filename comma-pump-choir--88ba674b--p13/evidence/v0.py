"""Independent reversibility probe. Each pair gives the old/new common tone above its bass."""
from fractions import Fraction as Q
from math import log2, prod

handovers = [('E4', Q(5, 2), Q(3)), ('A3', Q(2), Q(3, 2)),
             ('D4', Q(2), Q(3)), ('G4', Q(4), Q(3))]
bass = Q(132)
for pitch, leaving, arriving in handovers:
    next_bass = bass * leaving / arriving
    print(f'{pitch}: {bass} × {leaving} ÷ {arriving} = {next_bass} Hz')
    bass = next_bass
drift = bass / 132
assert drift == Q(80, 81)
print(f'last/first = {drift}, {1200 * log2(drift):+.6f} cents')
# Releasing A3 permits the last three chords to rise together.
assert prod(a/b for _, a, b in handovers) * Q(81, 80) == 1
print(f'released A3: 220 → {220 * Q(81, 80)} Hz; last/first = 1')
