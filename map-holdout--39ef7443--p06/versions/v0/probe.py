"""Frozen affine leverage probe. No project imports."""
import json
import numpy as np

pixels = np.array([[0, 0], [1, 0], [1, 1], [0, 1], [.5, .4], [7, .2]])
design = np.column_stack((pixels, np.ones(len(pixels))))
truth = design @ [[2., 1.], [-1., 3.], [100., 500.]]
observations = truth.copy()
observations[-1] += [30., 40.]
def pred(A, B, x):
    return x @ np.linalg.lstsq(A, B, rcond=None)[0]
all_fit = pred(design, observations, design)
hold = []
for i in range(len(design)):
    keep = np.arange(len(design)) != i
    hold.append(pred(design[keep], observations[keep], design[i]))
hold = np.array(hold)
miss = np.linalg.norm(hold - observations, axis=1)
insample = np.linalg.norm(all_fit - observations, axis=1)
clean = np.abs(pred(design, truth, design) - truth).max()
rank = int(np.linalg.matrix_rank(design[:2]))
print(json.dumps(dict(numpy=np.__version__, pixels=pixels.tolist(), truth=truth.tolist(),
                      observed=observations.tolist(), fitted=all_fit.tolist(), held=hold.tolist(),
                      held_miss_m=miss.tolist(), fitted_miss_m=insample.tolist(),
                      clean_max_abs_m=float(clean), two_point_rank=rank), indent=2))
assert insample[-1] < 5 and abs(miss[-1] - 50) < 1e-9 and clean < 1e-9 and rank < 3
