"""V0: can a column budget and independently compacted strata agree?"""
from math import exp, fsum, isclose, log

ice_density = 917.
masses = [240., 0., 360., 190.]
initial = [300., 320., 350., 275.]
rates = [log(2), .2, 0., .4]
solid = pore = 0.
for mass, rho, k in zip(masses, initial, rates):
    solid += mass / ice_density
    pore = (pore + mass * (1 / rho - 1 / ice_density)) * exp(-k)
layers = [mass / ice_density + mass * (1 / rho - 1 / ice_density) * exp(-sum(rates[i:]))
          for i, (mass, rho) in enumerate(zip(masses, initial))]
print(f"annual recurrence: {solid+pore:.15f} m; direct layers: {fsum(layers):.15f} m")
print(f"total input: {fsum(masses):g} kg/m²; zero-accumulation layer: {layers[1]:g} m")
assert isclose(solid + pore, fsum(layers), abs_tol=1e-12) and layers[1] == 0
