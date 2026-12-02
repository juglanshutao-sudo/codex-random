"""Compare variance and category agreement for paired categorical draws."""
import argparse
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
import sys

from urn_model import Case, describe
from urn_study import experiment
from urn_frontier import at_least, frontier

FIXTURES = Path(__file__).resolve().parent/'examples/fixtures.json'


def read_cases(path):
    data = json.loads(path.read_text(encoding='utf8'), parse_float=Decimal)
    rows = data if isinstance(data,list) else [data]
    cases = [Case.from_dict(row) for row in rows]
    if not cases or len({case.name for case in cases}) != len(cases):
        raise ValueError('provide at least one case and unique case names')
    return cases


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest='command', required=True)
    ins = commands.add_parser('inspect',help='inspect exact single-pair metrics and joint tables')
    ins.add_argument('--input',type=Path,help='custom case JSON or array of cases')
    ins.add_argument('--case',help='case name (default: first custom case, or middle-common)')
    ins.add_argument('--json',action='store_true',help='include the exact joint matrices')
    front = commands.add_parser('frontier',help='minimize variance subject to a category-agreement requirement')
    front.add_argument('--input',type=Path,help='custom case JSON or array of cases')
    front.add_argument('--case',help='case name (default: first custom case, or middle-common)')
    front.add_argument('--agreement',help='minimum label agreement, e.g. 1/10')
    front.add_argument('--json',action='store_true',help='include exact joint tables attaining each result')
    run = commands.add_parser('run',help='write a reproducible paired study to a new directory')
    run.add_argument('--input',type=Path,help='custom case JSON or array; default: registered suite')
    run.add_argument('--out',type=Path,required=True)
    run.add_argument('--draws',type=int,default=128,help='pairs per block (default 128)')
    run.add_argument('--replicates',type=int,default=512,help='independent blocks (default 512)')
    run.add_argument('--seed',type=int,default=20261201)
    return cli


def main():
    cli = parser()
    args = cli.parse_args()
    try:
        cases = read_cases(args.input or FIXTURES)
        if args.command == 'run':
            checks = experiment(cases,args.out,args.draws,args.replicates,args.seed,args.input is None)
            print(f'{len(cases)} cases × 4 methods × {args.replicates} blocks × {args.draws} draws')
            print(args.out)
            for key,result in checks.items():
                print(f'{key}  {"supported" if result else "refuted"}')
            return
        name = args.case or (cases[0].name if args.input else 'middle-common')
        by_name = {case.name:case for case in cases}
        if name not in by_name:
            raise ValueError(f'unknown case {name!r}; available: {", ".join(by_name)}')
        if args.command == 'frontier':
            points = frontier(by_name[name])
            if args.agreement is None:
                solution = None
            else:
                try:
                    threshold = Fraction(args.agreement)
                except (ValueError, ZeroDivisionError) as err:
                    raise ValueError('agreement must be a rational probability') from err
                solution = at_least(points, threshold)
            if args.json:
                data = dict(input=by_name[name].export(), vertices=[p.export() for p in points])
                if solution is not None:
                    data.update(minimum_agreement=str(threshold),solution=solution.export())
                print(json.dumps(data,ensure_ascii=False,indent=2))
            else:
                print(f'{name}  |  efficient frontier')
                print(f'{"agreement":>12} {"minimum variance":>19}')
                for point in points:
                    print(f'{str(point.agreement):>12} {str(point.variance):>19}')
                if solution is not None:
                    print(f'At least {threshold}: variance {solution.variance}, achieved agreement {solution.agreement}')
            return
        doc = describe(by_name[name])
        if args.json:
            print(json.dumps(doc,ensure_ascii=False,indent=2))
            return
        print(f'{name}  |  target E[D] = {doc["methods"]["independent"]["mean"]}')
        print(f'{"method":<14} {"P[X=Y]":>9} {"Var(D)":>12} {"Cov(fX,fY)":>14}')
        for method,m in doc['methods'].items():
            print(f'{method:<14} {m["agreement"]:>9} {m["variance"]:>12} {m["covariance"]:>14}')
    except (ValueError, OSError, OverflowError) as e:
        cli.exit(2,f'error: {e}\n')


if __name__ == '__main__':
    main()
