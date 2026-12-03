"""A separate prespecified low-limit arm; validity requires exogenous allocation."""
import numpy as np
from rank_interval import rank_interval
from rkm import staircase


def low_limit_arm(values, seen, limits, threshold, p, floor):
    if not np.isfinite(threshold) or threshold<floor:
        raise ValueError("preassigned limit must be finite and at least the physical floor")
    group = np.asarray(limits)==threshold
    count = int(group.sum())
    result = dict(prespecified_limit=float(threshold),n=count,
                  requirement="assignment_to_this_limit_independent_of_latent_concentration")
    if count==0:
        return dict(**result,status="no_matching_samples",interval=None)
    step=staircase(np.asarray(values)[group],np.asarray(seen)[group])
    interval=rank_interval(step,p,floor)
    status="whole_support" if interval['ci_type']=="both_open" else "issued"
    return dict(**result,status=status,interval=interval)
