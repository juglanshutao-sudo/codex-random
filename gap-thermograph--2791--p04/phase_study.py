"""Shift the logger's sampling clock over the same physical outages."""
import argparse
import itertools
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

from thermograph import HORIZON, METHODS, SCENARIOS, Reconstruction, Trace, wave, write_csv


def sample_clock(step, phase):
    times = {0, HORIZON}
    for i in range(HORIZON // step + 1):
        t = (i + phase) * step
        if 0 < t < HORIZON:
            times.add(t)
    return sorted(times)


def matched_pair():
    """Solve for the cooling environment that exactly recovers the initial temperature."""
    tau, half, initial, hot, threshold = 8, 20, 5, 12, 8
    decay = math.exp(-half / tau)
    peak = hot + (initial - hot) * decay
    cold = (initial - peak * decay) / (1 - decay)
    pulse = Trace(initial, [(0, half, hot), (half, 2 * half, cold)], tau)
    duration = pulse.duration(threshold, 0, 2 * half)
    return dict(tau_min=tau, hot_C=hot, cold_C=cold, initial_C=initial,
                visible_after_C=pulse.at(2 * half), peak_C=peak, flat_min=0,
                pulse_min=duration, minimax_lower_min=duration / 2)


def study(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, groups = [], defaultdict(list)
    unique = defaultdict(set)
    for name, tau in itertools.product(SCENARIOS, (4, 8, 16)):
        tr = wave(name, tau)
        for step, phase in itertools.product((1, 2, 4), (0, 0.25, 0.5, 0.75)):
            samples = [(t, tr.at(t)) for t in sample_clock(step, phase)]
            for lo, length in itertools.product((12, 20, 28, 36, 48, 60, 72), (8, 16, 32, 48)):
                hi = lo + length
                observed = [(t,y) for t,y in samples if not lo < t < hi]
                left = max(t for t, _ in observed if t <= lo)
                right = min(t for t, _ in observed if t >= hi)
                truth = tr.duration(8, lo, hi)
                subsets = ['all']
                if truth > 0:
                    subsets.append('event')
                if (tr.at(lo)-8)*(tr.at(hi)-8) < 0 and len(tr.intervals(8, lo, hi)) == 1:
                    subsets.append('single')
                for subset in subsets:
                    unique[subset].add((name, tau, lo, hi))
                for method in METHODS:
                    estimate = Reconstruction(observed, method).duration(8, lo, hi)
                    delta = estimate - truth
                    rows.append((name,tau,lo,hi,step,phase,left,right,method,truth,estimate,delta))
                    for subset in subsets:
                        groups[step,phase,subset,method].append(delta)
    write_csv(out/'phase-trials.csv',
              'wave tau_min lo_min hi_min step_min phase_fraction last_prior_min first_after_min method truth_min estimate_min error_min',rows)
    summary = [(*key,len(values),statistics.mean(map(abs,values)),statistics.mean(values))
               for key,values in sorted(groups.items())]
    write_csv(out/'phase-summary.csv', 'step_min phase_fraction subset method n mae_min bias_min', summary)
    result = dict(physical_windows={key:len(value) for key,value in unique.items()},
                  sampling_designs=12, trial_method_rows=len(rows), same_model_pair=matched_pair())
    (out/'phase-study.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    print(json.dumps(study(parser.parse_args().out), indent=2))
