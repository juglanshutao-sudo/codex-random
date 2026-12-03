"""Paired four-neighbor KAM and support comparison on a single ANG scan."""
import argparse
import csv
from collections import defaultdict
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from kam import TOL_DEG, edges, read_ang


def pixel_pair(scan, col, row, lower, upper):
    point = scan.points[col, row]
    audit = list(edges(scan, (col, row), upper))
    upper_edges = [e for e in audit if e['reason'] == 'included']
    retained = [e for e in upper_edges if e['angle_deg'] <= lower + TOL_DEG]
    added = [e for e in upper_edges if e['angle_deg'] > lower + TOL_DEG]
    kam_low = sum(e['angle_deg'] for e in retained) / len(retained) if retained else None
    kam_high = sum(e['angle_deg'] for e in upper_edges) / len(upper_edges) if upper_edges else None
    zone = 'no_phase_contact'
    if point.orientation is None:
        zone = 'unindexed'
    elif any(e['reason'] == 'different_phase' for e in audit):
        zone = 'phase_contact'
    return dict(col=col, row=row, x=point.x, y=point.y, phase=point.phase, zone=zone,
                support_low=len(retained), support_high=len(upper_edges),
                kam_low_deg=kam_low, kam_high_deg=kam_high,
                paired_delta_deg=kam_high-kam_low if retained else None,
                added_neighbors=len(added),
                added_directions='|'.join(e['direction'] for e in added),
                added_angles_deg='|'.join(str(e['angle_deg']) for e in added))


def summarize(pixels):
    both = [p for p in pixels if p['support_low']]
    high = [p for p in pixels if p['support_high']]
    added = sum(p['added_neighbors'] for p in pixels)
    deltas = [p['paired_delta_deg'] for p in both]
    return dict(pixels=len(pixels), supported_low=len(both), supported_high=len(high),
                newly_supported=len(high)-len(both), missing_both=len(pixels)-len(high),
                changed_support=sum(p['added_neighbors']>0 for p in pixels),
                added_directed_edges=added,
                paired_median_delta_deg=median(deltas) if deltas else None,
                paired_mean_delta_deg=sum(deltas)/len(deltas) if deltas else None)


def contrast(scan, lower, upper):
    if not 0 <= lower < upper <= 180:
        raise ValueError('thresholds must satisfy 0 <= low < high <= 180 degrees')
    pixels = []
    groups = defaultdict(list)
    for row in range(scan.height):
        for col in range(scan.width):
            record = pixel_pair(scan, col, row, lower, upper)
            pixels.append(record)
            groups[record['phase'], record['zone']].append(record)
    return pixels, dict(input_sha256=scan.digest, width=scan.width, height=scan.height,
                        low_deg=lower, high_deg=upper, all_pixels=summarize(pixels),
                        phase_and_contact=[dict(phase=phase,zone=zone,**summarize(group))
                                           for (phase,zone),group in sorted(groups.items())])


def save_comparison(output, pixels, summary):
    if output.exists():
        raise ValueError(f'output already exists: {output}; choose a new directory')
    output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        staging = Path(temp)/'comparison'
        staging.mkdir()
        for name, records in [('pixels.csv',pixels),('by_phase.csv',summary['phase_and_contact'])]:
            with (staging/name).open('w',newline='') as stream:
                writer = csv.DictWriter(stream,fieldnames=records[0].keys())
                writer.writeheader()
                writer.writerows(records)
        (staging/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
        staging.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ang',type=Path)
    parser.add_argument('--thresholds',type=float,nargs=2,metavar=('LOW','HIGH'),required=True)
    parser.add_argument('--out',type=Path,help='export per-pixel evidence to a fresh directory')
    args = parser.parse_args()
    try:
        pixels, summary = contrast(read_ang(args.ang),*args.thresholds)
        if args.out:
            save_comparison(args.out,pixels,summary)
        print(json.dumps(summary,indent=2))
    except (ValueError,OSError) as exc:
        parser.exit(2,f'{parser.prog}: {exc}\n')


if __name__ == '__main__':
    main()
