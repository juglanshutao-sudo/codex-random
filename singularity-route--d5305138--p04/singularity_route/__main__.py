import argparse
import csv
import json
from pathlib import Path
from .control import Arm, METHODS, track, metrics
from .study import study,write_csv
from .visual import replay, movie


def main():
    parser=argparse.ArgumentParser(description='Simulate a position-controlled planar three-link arm.')
    commands=parser.add_subparsers(dest='action',required=True)
    t=commands.add_parser('track',help='track an equally spaced x,y CSV')
    t.add_argument('arm',type=Path)
    t.add_argument('path',type=Path)
    t.add_argument('--method',choices=METHODS,default='adaptive-dls')
    t.add_argument('--amplitude',type=float,default=.075)
    t.add_argument('--threshold',type=float,default=.14)
    t.add_argument("--mp4",action="store_true",help="also encode replay.mp4 with FFmpeg")
    t.add_argument('--out',type=Path,default=Path('track-output'))
    s=commands.add_parser('study',help='reproduce the frozen experiment')
    s.add_argument('--out',type=Path,default=Path('study-output'))
    args=parser.parse_args()
    try:
        if args.action=='study':
            result=study(args.out)
            print(json.dumps({k:result[k] for k in ('H1','H2')}))
            return
        arm=Arm(**json.loads(args.arm.read_text()))
        with args.path.open(newline='') as file:
            reader=csv.DictReader(file)
            if reader.fieldnames!=['x','y']:
                raise ValueError('CSV header must be x,y')
            path=[[float(r['x']),float(r['y'])] for r in reader]
        rows=track(arm,path,args.method,args.amplitude,args.threshold)
        args.out.mkdir(parents=True,exist_ok=True)
        write_csv(args.out/'trace.csv',rows)
        summary=metrics(rows)
        (args.out/'metrics.json').write_text(json.dumps(summary,indent=2)+'\n')
        replay(arm,path,rows,args.out)
        if args.mp4:
            movie(arm,path,rows,args.out/"replay.mp4")
        print(json.dumps(summary))
    except (ValueError,OSError,TypeError) as exc:
        parser.exit(2,f'Input/output error: {exc}\n')

if __name__=='__main__':
    main()
