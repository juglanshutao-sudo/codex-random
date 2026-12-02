"""Disparity Horizon: confidence sets and reproducible stereo measurement experiments."""
import argparse
import json
import math
from inference import endpoints
from phase_envelope import bounds
from study import run_study, TRIALS, SEEDS


def measure(d, sigma, focal, baseline, step):
    if not all(math.isfinite(v) and v>0 for v in (focal,baseline)):
        raise ValueError("focal length and baseline must be finite and positive")
    record = {}
    for method in ("inverse","delta","expanded"):
        low, high = endpoints(d,sigma,focal*baseline,method,step)
        shape = ("withheld" if method=="delta" else "empty") if math.isnan(high) else (
            "unbounded" if math.isinf(high) else "finite")
        record[method] = dict(shape=shape,lower=float(low) if math.isfinite(low) else None,
                              lower_inclusive=bool(math.isfinite(low) and low>0),
                              upper=float(high) if math.isfinite(high) else None)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action",required=True)
    m = sub.add_parser("measure",help="convert an observed disparity into depth sets")
    m.add_argument("disparity",type=float,help="signed observed disparity in pixels")
    m.add_argument("--sigma",type=float,required=True,help="known Gaussian disparity noise SD in pixels")
    m.add_argument("--focal",type=float,required=True,help="rectified focal length in pixels")
    m.add_argument("--baseline",type=float,required=True,help="camera baseline in desired depth units")
    m.add_argument("--step",type=float,default=0,help="quantization step in pixels for expanded set")
    phase = sub.add_parser("phase-envelope",help="bound inverse coverage over every grid phase")
    phase.add_argument("--steps",type=float,nargs="+",default=[.25,.5,1.,2.,4.],
                       help="positive quantization steps divided by the known noise SD")
    s = sub.add_parser("study",help="run the paired factorial sweep and analytic oracle")
    s.add_argument("--out",required=True,help="new or empty directory for CSV and JSON evidence")
    s.add_argument("--trials",type=int,default=TRIALS,help="number of draws per seed/cell")
    s.add_argument("--seeds",nargs="+",type=int,default=SEEDS,help="one or more distinct nonnegative seeds")
    a = parser.parse_args()
    try:
        if a.action == "measure":
            result = measure(a.disparity,a.sigma,a.focal,a.baseline,a.step)
        elif a.action == "phase-envelope":
            result = [bounds(h,m) for h in a.steps for m in ("inverse","expanded")]
        else:
            result = run_study(a.out,a.trials,a.seeds)
    except (ValueError,OSError,FloatingPointError,OverflowError) as err:
        parser.error(str(err))
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__ == "__main__":
    main()
