"""Plan and publish one tabletop Foley rehearsal edition."""
import argparse
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from planner import solve


def publish(score, result, destination):
    from render import render_audio, render_pdf, save_csv
    if os.path.lexists(destination):
        raise FileExistsError(f'{destination} already exists; choose a new output directory')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='.foley-', dir=destination.parent) as staging:
        edition = Path(staging) / 'edition'
        edition.mkdir()
        rows = result['schedule']
        render_audio(score, rows, edition/'rehearsal.wav')
        render_pdf(score, rows, edition/'score.pdf', result['rehearsal'])
        save_csv(rows, edition/'schedule.csv')
        (edition/'plan.json').write_text(json.dumps(result, indent=2)+'\n')
        if os.path.lexists(destination):
            raise FileExistsError(f'{destination} appeared during export; choose a new output directory')
        edition.rename(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('score', type=Path)
    parser.add_argument('--out', type=Path, help='publish PDF, WAV, CSV and plan JSON to a new directory')
    parser.add_argument('--reach-ms-per-cell', type=int, default=None,
                        help='override score travel time between bench cells (default score setting, or 0)')
    args = parser.parse_args()
    try:
        score = json.loads(args.score.read_text())
        result = solve(score, travel=args.reach_ms_per_cell)
        if args.out and result['status'] == 'feasible':
            publish(score, result, args.out)
        print(json.dumps(result, indent=2))
        return {'feasible':0,'infeasible':2,'unknown':3}[result['status']]
    except (OSError, ValueError) as exc:
        print('Score error: '+str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
