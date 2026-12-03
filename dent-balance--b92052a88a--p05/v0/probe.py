"""First experiment: plan one inch of the published 16 EPI example."""
from fractions import Fraction

for dents in (10, 12):
    prior = 0
    loads = []
    errors = []
    for position in range(1, dents + 1):
        ideal = Fraction(16 * position, dents)
        cumulative = int(ideal + Fraction(1, 2))
        loads.append(cumulative - prior)
        errors.append(abs(cumulative - ideal))
        prior = cumulative
    print(f"{dents} DPI -> {loads}; ends={sum(loads)}; worst prefix error={max(errors)} end")
