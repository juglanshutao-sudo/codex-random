"""Independent pencil-equation check, using exact ratios from US4699002A."""
from fractions import Fraction as F

empty = F(2274, 875) - 1
standard = F(2274, 970) - 1
reference = F(402, 1000) / (empty - standard)
sample_cell = reference * empty
rock = sample_cell - reference * (F(2278, 1126) - 1)
check = sample_cell - reference * (F(2274, 1033) - 1)
density = F(2444, 1000) / rock
for name, value in (("reference_cm3", reference), ("sample_cell_cm3", sample_cell),
                    ("rock_cm3", rock), ("density_g_cm3", density), ("check_cm3", check)):
    print(f"{name} {float(value):.9f}")
assert abs(rock - F(909, 1000)) < F(1, 1000)
assert abs(density - F(2688, 1000)) < F(2, 1000)
