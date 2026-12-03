"""Print the two V1 review counterexamples against the installed estimator."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from bragg import angles_for_span, compare, disturbances, peaks
from experiment import HERE, load_config, run


def examples():
    cfg = load_config(HERE/'settings.json')
    exact = dict(cfg, sample_noise_mrad=0, standard_noise_mrad=0, trials=1,
                 strain_ue=[400], bias_mrad=[0], spans_deg=[20, 100])
    with TemporaryDirectory() as tmp:
        decision = run(exact, Path(tmp))[0]
    noisy = dict(cfg, sample_noise_mrad=20)
    rows = peaks(noisy, angles_for_span(100), 400, 0, disturbances(noisy['seed'], 0))
    return dict(zero_noise=decision, nonpositive_sample_count=sum(r['sample_rad'] <= 0 for r in rows),
                statuses={name: value.reason for name, value in compare(rows, noisy).items()})


if __name__ == '__main__':
    print(json.dumps(examples(), indent=2))
