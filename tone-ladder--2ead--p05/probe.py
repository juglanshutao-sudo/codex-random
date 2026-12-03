"""V0: one patch with independently specified reflectances."""
from math import log10

paper, solid = 0.8, 0.08
middle = 0.65 * solid + 0.35 * paper
dp, ds, dm = [-log10(x) for x in (paper, solid, middle)]
area = (1 - 10 ** (dp - dm)) / (1 - 10 ** (dp - ds))
plate = 0.50 * 50 / area
assert abs(area - 0.65) < 1e-12
assert abs(plate - 38.46153846153846) < 1e-10
print(f'paper_D={dp:.6f} solid_D={ds:.6f} patch_D={dm:.6f}')
print(f'50% plate -> {100 * area:.6f}% apparent area')
print(f'50% target -> {plate:.6f}% plate by linear interval inversion')
