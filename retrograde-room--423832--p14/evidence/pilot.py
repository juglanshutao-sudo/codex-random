"""V0. Can one MIDI clock preserve reversed rests across independent time scales?"""
from fractions import Fraction as Q
from math import lcm

source = [('D4', Q(1, 3)), ('R', Q(1, 5)), ('A4', Q(2, 7))]
scale = Q(3, 2)
delay = Q(1, 11)
end = sum((d for _, d in source), Q())
forward = []
cursor = Q()
for name, duration in source:
    forward.append((name, cursor, cursor + duration))
    cursor += duration
mirror = [(name, delay + scale*(end-b), delay + scale*(end-a))
          for name, a, b in reversed(forward)]
boundaries = [q for _, a, b in mirror for q in (a, b)]
clock = lcm(*(q.denominator for q in boundaries))
assert all((q*clock).denominator == 1 for q in boundaries)
assert mirror[1][0] == 'R' and mirror[1][2] - mirror[1][1] == Q(3, 10)
assert mirror[-1][2] == delay + scale * end
print("Voice  | exact start | exact end | start tick | end tick")
for name, a, b in mirror:
    print(f"{name:6} | {str(a):11} | {str(b):9} | {int(a*clock):10} | {int(b*clock):8}")
print(f"Representable: PPQ {clock}. Fixed 480 PPQ rounds {sum((q*480).denominator != 1 for q in boundaries)}/{len(boundaries)} boundaries.")
print("Unrepresentable case: durations 1/181 and 1/193 need", lcm(181,193), "PPQ, above the SMF limit 32767. Reject exact export.")
