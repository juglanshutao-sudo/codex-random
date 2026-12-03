"""Run from a project directory, with Python 3; use executable CLI outputs."""
import itertools
import json
import math
import subprocess
import sys
from fractions import Fraction


def check(radius):
    b = 1.37
    n = Fraction(radius) ** 2
    vectors = [v for v in itertools.product(range(-6, 7), repeat=3)
               if 0 < sum(t*t for t in v) <= n]
    active = [v for v in vectors if all(t % 2 for t in v)]
    real = math.fsum((-1)**(sum(v) % 2) * math.erfc(b * math.hypot(*v))
                     / math.hypot(*v) for v in vectors)
    reciprocal = math.fsum(math.exp(-math.pi**2 * sum(t*t for t in v)/(4*b*b))
                           / sum(t*t for t in v) for v in active)
    expected = -(real + 4/math.pi*reciprocal - 2*b/math.sqrt(math.pi))
    row = json.loads(subprocess.check_output([
        sys.executable, '-B', 'ewald.py', '--length', '3.75', '--b', str(b),
        '--real', repr(radius), '--reciprocal', repr(radius)]))
    print(radius.hex(), 'exact counts', len(vectors), len(active),
          'CLI', row['real_vectors'], row['nonextinct_k_vectors'],
          'M expected/actual', format(expected,'.14g'), format(row['M'],'.14g'))


root = math.sqrt(3)
for r in (0., 1., math.nextafter(root, 0), root, math.nextafter(root, math.inf), 5.125):
    check(r)
