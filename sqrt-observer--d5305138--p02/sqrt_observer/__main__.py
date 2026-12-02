import argparse
import csv
import json
from pathlib import Path
import numpy as np
from .core import METHODS, validate
from .experiment import run_case
from .reference import reference
from .study import study, write_json


def main():
    parser = argparse.ArgumentParser(description='Evaluate finite-precision linear Gaussian observers.')
    commands = parser.add_subparsers(dest='command',required=True)
    attribution = commands.add_parser('attribution',help='rebuild the separate frozen input-rounding experiment')
    attribution.add_argument('--out',type=Path,default=Path('attribution-output'))
    s = commands.add_parser('study',help='rebuild the frozen matrix and figure')
    s.add_argument('--out',type=Path,default=Path('study-output'))
    r = commands.add_parser('run',help='filter a physical model and observation CSV')
    r.add_argument('model',type=Path)
    r.add_argument('observations',type=Path)
    r.add_argument('--dtype',choices=('float32','float64'),default='float32')
    r.add_argument('--method',choices=METHODS,default='qr')
    r.add_argument('--coordinates',choices=('raw','normalized'),default='raw')
    r.add_argument('--out',type=Path,default=Path('run-output'))
    args = parser.parse_args()
    try:
        if args.command=='attribution':
            from .attribution import attribution as run_attribution
            print(json.dumps(run_attribution(args.out),indent=2))
            return 0
        if args.command=='study':
            print(json.dumps(study(args.out),indent=2))
            return 0
        model = json.loads(args.model.read_text())
        a = validate(model)
        n,m = len(a['x']),len(a['H'])
        supplied = np.asarray(model.get('scale',[1]*n),float)
        if supplied.shape!=(n,) or not np.isfinite(supplied).all() or (supplied<=0).any():
            raise ValueError('invalid coordinate scale')
        scale = supplied if args.coordinates=='raw' else np.ones(n)
        with args.observations.open(newline='') as f:
            reader = csv.reader(f)
            if next(reader,None)!=[f'z{i}' for i in range(m)]:
                raise ValueError(f'expected CSV headers z0 through z{m-1} in order')
            z = np.array([[float(t) for t in row] for row in reader])
        if z.ndim!=2 or z.shape[1]!=m or not np.isfinite(z).all():
            raise ValueError('expected nonempty finite observations with matching column count')
        rows,status = run_case(model,z,reference(model,z),args.method,args.dtype,scale)
        args.out.mkdir(parents=True,exist_ok=True)
        write_json(args.out/'trajectory.json',rows)
        write_json(args.out/'status.json',{**status,'method':args.method,'coordinates':args.coordinates})
        print(json.dumps(status))
        return 1 if status['failure'] else 0
    except (ValueError,TypeError,KeyError,OSError,ZeroDivisionError) as exc:
        parser.exit(2,f'input or output error: {exc}\n')


if __name__=='__main__':
    raise SystemExit(main())
