"""Small pre-implementation feasibility probe. Requires PsychroLib 2.5.0."""
import json

import psychrolib as psy

psy.SetUnitSystem(psy.SI)
pressure = 101325
temps = (5, 35)
ratios = [psy.GetHumRatioFromRelHum(t, 0.8, pressure) for t in temps]
water = sum(ratios) / 2
energy = sum(psy.GetMoistAirEnthalpy(t, w) for t, w in zip(temps, ratios)) / 2
trial = psy.GetTDryBulbFromEnthalpyAndHumRatio(energy, water)
trial_rh = psy.GetRelHumFromHumRatio(trial, water, pressure)

def deficit(t):
    vapor = min(water, psy.GetSatHumRatio(t, pressure))
    return psy.GetMoistAirEnthalpy(t, vapor) + (water - vapor) * 4186 * t - energy

lo, hi = trial, max(temps)
ends = [deficit(lo), deficit(hi)]
assert trial_rh > 1 and ends[0] < 0 < ends[1]
for _ in range(48):
    mid = (lo + hi) / 2
    if deficit(mid) > 0:
        hi = mid
    else:
        lo = mid
root = (lo + hi) / 2
assert trial < root < max(temps) and abs(deficit(root)) < 1e-6
print(json.dumps({"rh_in_percent": 80, "inlet_temperatures_c": temps,
                  "dry_mass_fractions": [0.5, 0.5], "pressure_pa": pressure,
                  "all_vapor_trial_c": trial, "all_vapor_trial_rh_percent": 100 * trial_rh,
                  "bracket_energy_residuals_j_kg_da": ends, "equilibrium_c": root,
                  "liquid_g_kg_da": 1000 * (water - psy.GetSatHumRatio(root, pressure)),
                  "energy_residual_j_kg_da": deficit(root)}, indent=2))
