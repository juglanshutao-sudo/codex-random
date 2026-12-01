"""V0: prove inclusive-boundary errors are audible before building an editor."""
from math import sin, pi

tones = [(69, 71, 1, 64, 69, "soft"), (69, 71, 64, 127, 69, "bright")]
for velocity in (63, 64, 65):
    hits = [row[-1] for row in tones if row[0] <= 70 <= row[1] and row[2] <= velocity <= row[3]]
    print(f"note=70 velocity={velocity} matches={hits}")
# A 440 Hz mono sample, doubled at +12 semitones with integer sample steps.
source = [sin(2*pi*440*i/22050) for i in range(22050)]
transposed = source[::2]
crossings = sum(a <= 0 < b for a,b in zip(transposed, transposed[1:]))
print(f"root=69 key=81 step=2 frames={len(transposed)} rising_crossings={crossings} observed_hz={crossings*2}")
