import argparse
import csv
from dataclasses import asdict
import json
from pathlib import Path
from .model import Rig
from .solver import simulate
from .study import run_study,write_csv,dump


def main():
    cli=argparse.ArgumentParser(description='Simulate an oriented planar four-bar linkage.')
    sub=cli.add_subparsers(dest='command',required=True)
    sim=sub.add_parser('simulate')
    sim.add_argument('rig',type=Path)
    sim.add_argument('--method',choices=['rattle','rk4','triple'],default='rattle')
    sim.add_argument('--out',type=Path,default=Path('run'))
    study=sub.add_parser('study')
    study.add_argument('--out',type=Path,default=Path('study-out'))
    composition=sub.add_parser('composition-study')
    composition.add_argument('--out',type=Path,default=Path('composition-out'))
    play=sub.add_parser('replay')
    play.add_argument('run',type=Path)
    play.add_argument('--out',type=Path,default=Path('motion.gif'))
    cli_args=cli.parse_args()
    try:
        if cli_args.command=='composition-study':
            from .composition_study import run
            print(json.dumps(run(cli_args.out),indent=2))
        elif cli_args.command=='study':
            print(json.dumps(run_study(cli_args.out),indent=2))
        elif cli_args.command=='replay':
            from .visual import replay
            rig=Rig(**json.loads((cli_args.run/'rig.json').read_text()))
            with (cli_args.run/'trajectory.csv').open() as stream:
                replay(rig,list(csv.DictReader(stream)),cli_args.out,cli_args.out.with_suffix('.png'))
        else:
            rig=Rig(**json.loads(cli_args.rig.read_text()))
            rows,info=simulate(rig,cli_args.method)
            cli_args.out.mkdir(parents=True,exist_ok=True)
            write_csv(cli_args.out/'trajectory.csv',rows)
            dump(cli_args.out/'rig.json',asdict(rig))
            dump(cli_args.out/'summary.json',info)
            print(json.dumps(info,indent=2))
            return int(info['status']!='ok')
    except (OSError,ValueError,TypeError,KeyError) as exc:
        cli.exit(2,f'constraint-rig: {exc}\n')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
