"""Compare the revised arithmetic with the retained V1 observations and verdict."""
import csv
import json
from pathlib import Path
import sys


def compare(saved, current):
    def load_trials(path):
        with (path/'trials.csv').open() as f:
            return list(csv.DictReader(f))
    old, new = map(load_trials,(saved,current))
    assert len(old)==len(new)==576
    metrics = {'clean_mse','level_mse','between_mse','noisy_mse'}
    largest = 0.
    for a,b in zip(old,new):
        for k in a:
            if k in metrics:
                largest = max(largest,abs(float(a[k])-float(b[k])))
            else:
                assert a[k] == b[k], (k,a,b)
    assert largest < 1e-14, largest
    a,b = [json.loads((p/'summary.json').read_text()) for p in (saved,current)]
    assert a['hypothesis_supported']==b['hypothesis_supported']==False
    assert a['seed_ids']==b['seed_ids']
    assert len(a['comparisons'])==len(b['comparisons'])==24
    for x,y in zip(a['comparisons'],b['comparisons']):
        for key in x:
            if key in {'median_difference','minimum','maximum'}:
                assert abs(x[key]-y[key]) < 1e-14
            else:
                assert x[key] == y[key]
    print(f'All 2304 metrics checked; maximum V1 difference {largest:.3g}; all 24 paired verdict summaries agree.')


if __name__ == "__main__":
    compare(Path(sys.argv[1]),Path(sys.argv[2]))
