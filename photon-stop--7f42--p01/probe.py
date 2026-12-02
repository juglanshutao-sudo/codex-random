"""Print an independently seeded comparison of sensor and object objectives."""
import json
from model import STEPS, Operator, relative_error, richardson_lucy, validation_curve
from scenes import make_trial

truth, counts, fit, val, _, _ = make_trial("probe", "line", 2., 0)
operator = Operator.gaussian(truth.shape, 1.8)
loss = validation_curve(fit, val, operator)
err = [float(relative_error(x/2, truth)) for _, x, _ in richardson_lucy(counts, operator)]
print(json.dumps({
    "family": "line", "partition": "probe", "replicate": 0, "exposure": 2.,
    "true_sigma": 1.5, "assumed_sigma": 1.8, "total": int(counts.sum()),
    "fit": int(fit.sum()), "validation": int(val.sum()), "steps": STEPS,
    "sensor_nll": loss.tolist(), "object_nmse": err,
    "selected_iteration": STEPS[loss.argmin()], "oracle_iteration": STEPS[err.index(min(err))]
}, indent=2))
