"""Reproduce the frozen Damage Atlas experiment with the Python standard library."""
import argparse
import csv
import json
import random
from pathlib import Path

from damage import Frame
from oracle import fill, partitions

PENALTIES = [0, 4, 12, 24, 48]


def unit_points(points):
    return [[x, y, x+1, y+1] for x, y in points]


def inputs():
    frames = []
    for seed in range(64):
        chosen = random.Random(seed).sample(range(64), 6)
        frames.append(dict(id=f"seed-{seed:02d}", rects=unit_points((j % 8, j // 8) for j in chosen)))
    diagnostics = {
        "witness": unit_points([(7, 7), (7, 1), (2, 0), (0, 7)]),
        "checkerboard": unit_points([(x, y) for x in range(4) for y in range(4) if (x+y) % 2 == 0]),
        "two-clusters": unit_points([(0, 0), (0, 1), (1, 1), (7, 6), (7, 7), (6, 7)]),
        "collinear": unit_points([(i, 1) for i in [0, 1, 3, 4, 6, 7]]),
        "nested": [[0, 0, 8, 8], [1, 1, 7, 7], [2, 2, 6, 6], [3, 3, 5, 5]],
        "overlap": [[0, 0, 4, 4], [2, 2, 6, 6], [4, 1, 8, 5], [1, 4, 5, 8]],
    }
    frames.extend(dict(id=name, rects=rs) for name, rs in diagnostics.items())
    return frames


def simulate(frames):
    rows = []
    for item in frames:
        frame = Frame(item['rects'])
        # Independent restricted-growth enumeration, including every output size.
        by_count = {}
        for groups in partitions(len(frame.rects)):
            pixels = fill(frame.rects, groups)
            k = len(groups)
            by_count[k] = min(pixels, by_count.get(k, pixels))
        expected = {k: frame.total_fill(gs) for k, gs in frame.frontier().items()}
        if expected != by_count:
            raise RuntimeError(f"partition oracle disagrees for {item['id']}")
        for penalty in PENALTIES:
            methods = frame.compare(penalty)
            best = methods['exact']['cost']
            for name, report in methods.items():
                row = dict(frame=item['id'], cohort='main' if item['id'].startswith('seed-') else 'diagnostic',
                           penalty=penalty, method=name, **report,
                           excess_cost=report['cost'] - best)
                for key in ['groups', 'boxes']:
                    row[key] = json.dumps(row[key], separators=(',', ':'))
                rows.append(row)
    return rows


def summarize(rows):
    cases = [r for r in rows if r['cohort'] == 'main' and r['method'] == 'greedy']
    counts = []
    for penalty in PENALTIES:
        selected = [r for r in cases if r['penalty'] == penalty]
        hits = sum(100*r['excess_cost'] >= 5*(r['cost'] - r['excess_cost']) for r in selected)
        counts.append(dict(penalty=penalty, conditions=len(selected), above_or_at_5pct=hits,
                           greedy_optimal=sum(r['excess_cost'] == 0 for r in selected)))
    hits = sum(r['above_or_at_5pct'] for r in counts)
    worst = max(cases, key=lambda r: r['excess_cost'] / (r['cost'] - r['excess_cost']))
    return dict(conditions=len(cases), threshold_count=32, observed_count=hits,
                supported=hits >= 32, by_penalty=counts,
                highest_relative_gap=dict(frame=worst['frame'], penalty=worst['penalty'],
                                          greedy=worst['cost'], exact=worst['cost'] - worst['excess_cost']))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out', type=Path, required=True, help="directory for result files")
    out = cli.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    frames = inputs()
    rows = simulate(frames)
    summary = summarize(rows)
    write_json(out / 'frames.json', dict(frames=frames))
    with (out / 'conditions.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    write_json(out / 'summary.json', summary)
    print(f"{len(frames)} frames, {len(rows)} strategy rows, all fixed-count optima checked.")
    print(f"Main: {summary['observed_count']}/{summary['conditions']} conditions at or above 5% gap; "
          f"threshold {summary['threshold_count']}; supported={summary['supported']}.")


if __name__ == '__main__':
    main()
