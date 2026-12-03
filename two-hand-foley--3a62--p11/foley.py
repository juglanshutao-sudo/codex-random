"""CLI for planning and rendering a tabletop Foley scene."""
import argparse
import json
from pathlib import Path
import sys

from planner import ScoreError, solve


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('score', type=Path)
    parser.add_argument('--out', type=Path, help='write schedule.csv, score.pdf and rehearsal.wav on success')
    args=parser.parse_args()
    try:
        score=json.loads(args.score.read_text())
        result=solve(score)
        if args.out and result['status']=='feasible':
            from render import render_audio, render_pdf, save_csv
            args.out.mkdir(parents=True,exist_ok=True)
            rows=result['schedule']
            render_audio(score,rows,args.out/'rehearsal.wav')
            render_pdf(score,rows,args.out/'score.pdf')
            save_csv(rows,args.out/'schedule.csv')
        print(json.dumps(result,indent=2))
        return {'feasible':0,'infeasible':2,'unknown':3}[result['status']]
    except (OSError,ValueError,UnicodeError) as exc:
        print('Score error: '+str(exc),file=sys.stderr)
        return 1


if __name__=='__main__':
    sys.exit(main())
