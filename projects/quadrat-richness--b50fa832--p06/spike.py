"""V0 stress case: patches wrap or truncate, multiple centers collide near saturation."""
import numpy as np

from quadrat import choose_plots, make_map, rng_for

counts = [0, 1, 5, 28, 63, 64]
for boundary in ("torus", "fixed"):
    field = make_map(8, counts, "patch5", boundary, rng_for(9103))
    sites = choose_plots(8, 16, "stratified", boundary, rng_for(931))
    strata = (sites // 8 // 2) * 4 + sites % 8 // 2
    print(boundary, "realized counts", field.sum(axis=0).tolist(),
          "unique cells", len(set(sites)), "unique strata", len(set(strata)))
    np.testing.assert_array_equal(field.sum(axis=0), counts)
    assert len(set(sites)) == len(set(strata)) == 16
