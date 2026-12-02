"""Analyze your own rational triangle or repeat the registered experiment."""
import argparse
import csv
import json
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

from triangles import MOVES, analyze, family, move


def survey(dest):
    dest.mkdir(parents=True,exist_ok=True)
    totals = Counter()
    with (dest/'cases.jsonl').open('w',encoding='utf8') as out, (dest/'counts.csv').open('w',newline='',encoding='utf8') as raw:
        writer = csv.writer(raw,lineterminator='\n')
        writer.writerow(['grid','case','t','closed','interior','boundary','role'])
        for d in range(2,13):
            for tag in ['reference','control',*MOVES]:
                pts = family(d,control=tag=='control')
                if tag in MOVES:
                    pts = move(pts,tag,d)
                res = analyze(pts)
                if res['label'] != 'degenerate':
                    counts = res.pop('closed')
                    interiors = res.pop('interior')
                    actual = res['denominator']
                    for t,(n,i) in enumerate(zip(counts,interiors)):
                        if tag=='reference':
                            goal = ((d-1)*t*t+(d+1)*t)//2+1
                            if res['period']!=1 or n!=goal:
                                raise ArithmeticError(f"reference mismatch grid={d}, t={t}")
                        if tag=='control':
                            q=t//d
                            goal=(q+1)*(t+1)-d*q*(q+1)//2
                            if res['period']!=d or n!=goal:
                                raise ArithmeticError(f"control mismatch grid={d}, t={t}")
                        writer.writerow([d,tag,t,n,i,'' if i is None else n-i,
                                         'holdout' if t>=3*actual else 'fit'])
                out.write(json.dumps(dict(grid=d,case=tag,**res),separators=(',',':'))+'\n')
                if tag in MOVES:
                    totals[res['label']]+=1
    print(json.dumps(dict(sorted(totals.items()))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command",required=True)
    run = subs.add_parser("survey",help="repeat D=2..12 experiment")
    run.add_argument("output",type=Path)
    check = subs.add_parser("inspect",help="emit a single full certificate as JSON")
    inp = check.add_mutually_exclusive_group(required=True)
    inp.add_argument("--grid",type=int)
    inp.add_argument("--file",type=Path,help='JSON array of 3 pairs; fractions may be strings')
    check.add_argument("--move",choices=MOVES)
    check.add_argument("--control",action="store_true")
    args = parser.parse_args()
    if args.command=="survey":
        survey(args.output)
        return
    if args.file and (args.move or args.control):
        parser.error("--move and --control require --grid")
    try:
        if args.file:
            data=json.loads(args.file.read_text(encoding='utf8'),parse_float=F)
            if not isinstance(data,list) or any(not isinstance(pair,list) for pair in data):
                raise ValueError("expected an array of vertex pairs")
            if any(isinstance(z,bool) for pair in data for z in pair):
                raise ValueError("boolean coordinate")
            pts=[tuple(F(z) for z in pt) for pt in data]
        else:
            pts=family(args.grid,args.control)
            if args.move:
                pts=move(pts,args.move,args.grid)
        res=analyze(pts)
        if 'closed' in res:
            res['boundary']=[None]+[n-i for n,i in zip(res['closed'][1:],res['interior'][1:])]
        print(json.dumps(res,indent=2))
    except (ValueError,TypeError,ZeroDivisionError,OSError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
