"""Verify the predeclared primary endpoint, raw observations, and reference values."""
import argparse
import csv
import math
from pathlib import Path

import numpy as np

from area import disk_lattice_variance, study_cases, summarize
from run import load_run


def verify(folder):
    groups = load_run(folder)
    assert [g[0] for g in groups] == study_cases()
    with (folder/'summary.csv').open() as file:
        archived = list(csv.DictReader(file))
    assert len(archived) == 18
    for i, (case, samples) in enumerate(groups):
        rows = summarize(case, samples)
        for j, row in enumerate(rows):
            saved = archived[3*i+j]
            assert int(saved['case']) == i and saved['method'] == row['method']
            for key, value in row.items():
                if key == 'method':
                    continue
                assert saved[key] == ('' if value is None else str(value))
            assert row['repeats'] == 4096
            assert abs(row['bias']) <= 5 * math.sqrt(row['variance']/row['repeats'])
        iid_check = rows[0]['variance']/(case.area*(1-case.area)/case.m**2)
        assert 0.85 <= iid_check <= 1.15
        lattice = rows[1]
        print(f"m={case.m} {case.shape} {case.angle:g} deg: IID variance / binomial = {iid_check:.5f}")
        if case.shape == 'disk':
            expected = disk_lattice_variance(case)
            ratio = lattice['variance']/expected
            assert 0.85 <= ratio <= 1.15
            print(f"  disk variance: theory={expected:.10g} observed/theory={ratio:.5f}")
        elif case.angle == 0:
            hits = samples['lattice']
            assert set(np.unique(hits)) == {0, case.m//2}
            frequency = float(np.mean(hits > 0))
            assert abs(frequency-0.25) <= 5*math.sqrt(0.25*0.75/len(hits))
            assert lattice['lower95'] > 1
            print(f"  observed nonzero frequency={frequency:.6f} expected=0.25")
        else:
            assert lattice['upper95'] < 1
    print('All predeclared checks and all 18 raw-to-summary comparisons passed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    verify(parser.parse_args().folder)
