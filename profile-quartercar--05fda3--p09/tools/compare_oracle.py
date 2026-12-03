"""Independently run the pinned authors' method 0 and compare both wheel paths."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model import interval_travel, SPEED
from roadiri import analyze


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('oracle', type=Path, help='Checkout of michalsorel/iri')
    args = parser.parse_args()
    source = args.oracle / 'python/iri.py'
    profile = ROOT / 'examples/reference/profile_1.txt'
    print('oracle sha256', hashlib.sha256(source.read_bytes()).hexdigest())
    print('profile sha256', hashlib.sha256(profile.read_bytes()).hexdigest())
    values = np.loadtxt(profile)
    # Some NumPy releases lack in1d; both inputs here are one-dimensional.
    if not hasattr(np, 'in1d'):
        np.in1d = np.isin
    with tempfile.TemporaryDirectory() as tmp:
        both = Path(tmp) / 'both.csv'
        np.savetxt(both, np.column_stack((values, -values[:, 1])), delimiter=',',
                   fmt='%.8f', header='distance,left,right', comments='')
        config = Path(tmp) / 'job.json'
        config.write_text(json.dumps({'distance_unit': 'm', 'elevation_unit': 'm',
            'sample_step_m': 0.25, 'init_m': SPEED*0.5,
            'segment_edges_m': list(range(478, 1019, 20)),
            'window_m': 7.62, 'window_step_m': 0.25}))
        result, _ = analyze(config, [both])
        for side, sign in [('left', 1), ('right_mirrored', -1)]:
            road = np.column_stack((values[:, 0], sign * values[:, 1]))
            infile = Path(tmp) / 'input.txt'
            outfile = Path(tmp) / 'result.txt'
            np.savetxt(infile, road, fmt='%.8f')
            sys.argv = [str(source), str(infile), str(outfile), '-method', '0',
                        '-segment_length', '20', '-start_pos', '478', '-filter_off']
            runpy.run_path(str(source), run_name='__main__')
            expected = np.loadtxt(outfile)[:, 2]
            key = 'left' if sign == 1 else 'right'
            measured = np.array([row[key]['iri_m_per_km'] for row in result['sections']])
            error = np.max(np.abs(expected - measured))
            print(f'{side}: {len(expected)} segments; max_abs_error={error:.12g} m/km')
            print('first three reference:', expected[:3], 'ours:', measured[:3])
            assert error < 1e-7
    z = 0.004 * np.sin(np.arange(801) * 0.25 * 2 * np.pi / 7.5)
    left = interval_travel(z, 0.25).sum() * 5
    right = interval_travel(-z, 0.25).sum() * 5
    wrong = interval_travel((z - z) / 2, 0.25).sum() * 5
    print(f'H2 opposite tracks: left={left:.9f}, right={right:.9f}, '
          f'paired={(left+right)/2:.9f}, elevation-first={wrong:.9f} m/km')
    assert left > 0 and abs(left-right) < 1e-12 and wrong == 0


if __name__ == '__main__':
    main()
