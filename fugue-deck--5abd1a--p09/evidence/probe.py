"""V0: test temporal reflection on asymmetric note/rest spans, using exact beats."""
from fractions import Fraction as Q

# durations are attached to tokens; rests occupy time and undergo reflection.
tokens = [('C4', Q(1, 3)), ('rest', Q(2, 3)), ('E4', Q(2)), ('G4', Q(1, 2))]
span = sum(d for _, d in tokens)
forward = []
now = Q(0)
for name, duration in tokens:
    forward.append((name, now, now + duration))
    now += duration
reflected = [(name, span - end, span - start) for name, start, end in reversed(forward)]
now = Q(0)
ticks = []
for (name, duration), (again, start, end) in zip(reversed(tokens), reflected):
    assert (name, now, now + duration) == (again, start, end)
    now += duration
    a, b = 480 * (Q(1, 2) + Q(3, 2) * start), 480 * (Q(1, 2) + Q(3, 2) * end)
    assert a.denominator == b.denominator == 1
    ticks.append((name, int(a), int(b)))
assert ticks == [('G4', 240, 600), ('E4', 600, 2040), ('rest', 2040, 2520), ('C4', 2520, 2760)]
print('offset=1/2 stretch=3/2 PPQ=480:', ticks)
