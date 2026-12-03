"""Run the normal CLI on the bundled single-track paper profile and verify events."""
import argparse
import contextlib
import csv
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'examples/reference'


def check_oracle(checkout, tmp, result):
    source = checkout / 'python/iri.py'
    output = tmp/'oracle.txt'
    if not hasattr(np, 'in1d'):
        np.in1d = np.isin
    original_args = sys.argv
    try:
        sys.argv = [str(source), str(REF/'profile_1.txt'), str(output), '-method', '0',
                    '-start_pos', '478', '-segment_length', '4', '-step', '0.25', '-filter_off']
        with contextlib.redirect_stdout(io.StringIO()) as log:
            runpy.run_path(str(source), run_name='__main__')
        print(log.getvalue().strip())
    finally:
        sys.argv = original_args
    windows = np.loadtxt(output)
    threshold = result['config']['event_threshold_m_per_km']
    field = result['short_windows']['left']
    assert len(windows) == field['complete_windows']
    qualifying = windows[windows[:, 2] >= threshold]
    # Build the expected union directly from the authors' published window scores.
    groups = []
    for start, end, value, _ in qualifying:
        if not groups or start > groups[-1][-1][1]:
            groups.append([])
        groups[-1].append((start, end, value))
    events = field['events']
    assert len(events) == len(groups)
    peak_errors = []
    for expected, actual in zip(groups, events):
        assert (actual['from_m'], actual['to_m']) == (expected[0][0], expected[-1][1])
        assert actual['window_count'] == len(expected)
        listed = [run['first_m'] + n*0.25 for run in actual['qualifying_starts']
                  for n in range(run['count'])]
        assert listed == [row[0] for row in expected]
        best = max(expected, key=lambda row: row[2])
        peak = actual['peak']
        assert (peak['from_m'], peak['to_m']) == best[:2]
        peak_errors.append(abs(peak['iri_m_per_km'] - best[2]))
    assert max(peak_errors) < 1e-7
    print(f'checked {len(windows)} candidates, exact qualifying start set ({len(qualifying)}), '
          f'{len(groups)} extents and peak locations, max peak |ΔIRI|={max(peak_errors):.12g} m/km')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', type=Path, help='save the single-track event list to JSON')
    parser.add_argument('--oracle', type=Path, help='pinned michalsorel/iri checkout for comparison')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        csv_path = tmp/'public-single-track.csv'
        with csv_path.open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['distance', 'left', 'right'])
            for distance, elevation in np.loadtxt(REF/'profile_1.txt'):
                writer.writerow([distance, elevation, ''])
        out = tmp/'report.json'
        subprocess.run([sys.executable, str(ROOT/'roadiri.py'), str(REF/'event-job.json'),
                        str(csv_path), '--output', str(out)], check=True)
        result = json.loads(out.read_text())
        assert result['short_windows']['paired']['events'] == []
        field = result['short_windows']['left']
        events = field['events']
        if args.save:
            args.save.write_text(json.dumps(field, ensure_ascii=False, indent=2) + '\n')
        print('input: 478–1022 m, 2177 points, one public track; other track empty')
        print('event_from_m event_to_m starts peak_from_m peak_IRI sections station_branches')
        for e in events:
            sections = ','.join(str(s['section']) for s in e['section_overlaps'])
            branches = ','.join(s['branch'] for s in e['station_spans'])
            print(f"{e['from_m']:9.2f} {e['to_m']:9.2f} {e['window_count']:5d} "
                  f"{e['peak']['from_m']:11.2f} {e['peak']['iri_m_per_km']:8.4f} "
                  f"{sections:>7} {branches}")
        if args.oracle:
            check_oracle(args.oracle, tmp, result)


if __name__ == '__main__':
    main()
