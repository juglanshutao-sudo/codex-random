"""Run one paired experiment. Coordinates supplied to this command use x units."""
import argparse
import json
from pathlib import Path

import numpy as np

from bands import Design, critical, example, generate, summarize, values_for


def main():
    p = argparse.ArgumentParser(description=__doc__)
    design = p.add_mutually_exclusive_group()
    design.add_argument("--n",type=int,default=12)
    design.add_argument("--design",help="custom design, e.g. --design=-3,-1,0,2,5")
    p.add_argument("--layout",choices=("even","leverage"),default="even")
    p.add_argument("--law",choices=("gaussian","student3","hetero"),default="gaussian")
    p.add_argument("--level",type=float,default=.95)
    p.add_argument("--point",help="fixed x; defaults to the exact design center")
    p.add_argument("--interval",nargs=2,metavar=("LOW","HIGH"))
    p.add_argument("--reps",type=int,default=8000)
    p.add_argument("--seed",type=int,default=128)
    p.add_argument("--raw",type=Path,help="save a,b,s and first sample in NPZ")
    args = p.parse_args()
    try:
        d = Design.build([float(s) for s in args.design.split(",")] if args.design is not None
                         else values_for(args.n,args.layout))
        point = args.point
        critical(d.x.size,args.level)
        z_point = d.standardize(point)
        bounds = args.interval if args.interval is not None else [d.x.min(),d.x.max()]
        z_bounds = [d.standardize(x) for x in bounds]
        if z_bounds[0] > z_bounds[1]:
            raise ValueError("interval endpoints must be ordered")
        raw,y,err = generate(d,args.law,args.seed,args.reps,include_error=True)
        result = summarize(d,raw,args.level,args.law,z_point,[("interval",z_bounds)])
        result.update(target="true conditional mean",level=args.level,seed=args.seed,
                      law=args.law,point=d.center if point is None else float(point),
                      point_input=point,point_z=z_point,point_offset=d.offset(point),
                      interval=[float(x) for x in bounds],interval_input=args.interval,interval_z=z_bounds,
                      first_fit=example(d,y,raw[0],args.level,[point,*bounds],err))
        if args.raw is not None:
            with args.raw.open("wb") as stream:
                np.savez_compressed(stream, stats=raw, x=d.x, first_y=y, first_error=err)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
