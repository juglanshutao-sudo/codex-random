"""Two-cell wall-bounded hand calculation, independent of the array solver."""
import json
import math

g = 9.81
dt_dx = .25 / math.sqrt(g)
naive_flux = math.sqrt(g) / 2  # Rusanov mass flux, both original velocities zero
cut_left = max(0, 1 - 1.2)
cut_right = max(0, 0 + 1.2 - 1.2)
balanced_flux = 0.5 * math.sqrt(g * max(cut_left, cut_right)) * (cut_left - cut_right)
for method, flux in [('centered', naive_flux), ('hydrostatic', balanced_flux)]:
    depths = [1 - dt_dx * flux, dt_dx * flux]
    print(json.dumps(dict(method=method, flux=flux, depth=depths, mass=sum(depths))))
    assert sum(depths) == 1 and (depths[1] == 0) == (method == 'hydrostatic')
