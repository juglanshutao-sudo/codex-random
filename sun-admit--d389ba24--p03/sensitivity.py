"""Post-review experiments. Reuse identical requests and weather across policies."""
import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean

from study import write_rows
from sunadmit import WEATHERS, make_trace, simulate


def sensitivity(out):
    out.mkdir(parents=True, exist_ok=True)
    records = []
    estimates = defaultdict(list)

    def compare(kind, weather, seed, trace, capacity, charge, start, baseline):
        full = simulate(trace, 'budget', capacity, initial_mj=charge)
        other = simulate(trace, baseline, capacity, initial_mj=charge)
        off = full['off_minutes'] - other['off_minutes']
        pp = 100 * (full['served'] - other['served']) / full['requests']
        record = dict(kind=kind, weather=weather, capacity=capacity, initial_mj=charge,
                      start_minute=start, length=len(trace), baseline=baseline)
        key = tuple(record.items())
        estimates[key].append((off, pp))
        records.append(dict(**record, seed=seed, requests=full['requests'],
                            budget_served=full['served'], baseline_served=other['served'],
                            budget_off=full['off_minutes'], baseline_off=other['off_minutes'],
                            service_delta_pp=round(pp, 8), off_delta_min=off))

    for weather in WEATHERS:
        for seed in range(100, 124):
            trace = make_trace(weather, seed)
            for cap in (1800, 3600, 7200):
                compare('ablation', weather, seed, trace, cap, cap//2, 0, 'clock')
            if weather != 'boulder':
                continue
            # Cropping retains original contiguous measurements and the request
            # stream for each seed. No wraparound, repetition or warmup.
            windows = [(0, 1440)] + [(s, 720) for s in (0, 240, 480, 720)]
            for start, length in windows:
                for charge in (720, 1800, 2880):
                    compare('startup', weather, seed, trace[start:start+length], 3600,
                            charge, start, 'greedy')
    summary = []
    for key, measures in estimates.items():
        off, pp = zip(*measures)
        summary.append(dict(key) | dict(mean_off_delta_min=round(mean(off),5),
                                         mean_service_delta_pp=round(mean(pp),5)))
    write_rows(out / 'sensitivity-runs.csv', records)
    write_rows(out / 'sensitivity-means.csv', summary)
    print(f'{len(records)} matched pairs in {len(summary)} conditions')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path('evidence'))
    sensitivity(parser.parse_args().out)
