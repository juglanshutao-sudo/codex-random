"""Independent pitch arithmetic probe. All integers count semitones above C."""
from itertools import product

checked = 0
for written, original_capo, shift, target_capo in product(range(12), range(12), range(-11, 12), range(12)):
    sounding = (written + original_capo + shift) % 12
    shape = (sounding - target_capo) % 12
    assert (shape + target_capo) % 12 == sounding
    checked += 1
# Concrete oracle from a player: C/E, originally capo II (D/F#), move up one.
assert [(note + 2 + 1) % 12 for note in (0, 4)] == [3, 7]
assert [(note + 2 + 1 - 3) % 12 for note in (0, 4)] == [0, 4]
print(f"{checked} pitch/capo/shift combinations agree")
print("C/E + original capo II + 1 semitone = Eb/G; capo III plays C/E")
