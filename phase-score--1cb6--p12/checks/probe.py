"""V0: resolve downbeat convention and prove finite clipping on a shared clock."""
from fractions import Fraction

def hits(k, n, rotation=0):
    return {((j*n + k-1)//k + rotation) % n for j in range(k)}

assert sorted(hits(3, 8)) == [0, 3, 6]
assert sorted(hits(3, 8, 1)) == [1, 4, 7]
assert hits(0, 8) == set() and hits(8, 8) == set(range(8))
coincidences = [i for i in range(241) if i % 15 == i % 16 == 0]
assert coincidences == [0, 240]
tempo_us = round(Fraction(60_000_000, 113))
tick_frames = Fraction(22050*tempo_us, 480*1_000_000)
end_tick = 241*120
last_note = (240*120, min(end_tick, 240*120 + 3*120))
assert last_note == (28800, 28920)
print(f"3/8 canonical {sorted(hits(3,8))}, +1 {sorted(hits(3,8,1))}")
print(f"15/16 cycle boundaries in 241 steps {coincidences}")
print(f"Final note ticks {last_note}, frame interval {tuple(round(t*tick_frames) for t in last_note)}")
