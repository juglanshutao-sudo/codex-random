"""Reproduce the ordered eigenvector and invariant-plane experiment."""
import argparse
import csv
import json
import math
import sys
from pathlib import Path
import numpy as np
import scipy
from refine import crossing
from eiglab import coupling, metrics, plane_rotation

DEFAULT_RTOL = 32 * np.finfo(float).eps


def number(value, name):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite real number")
    if abs(value) > 1e100:
        raise ValueError(f"{name} exceeds supported magnitude 1e100")
    return float(value)


def matrix(value, shape, name):
    raw = np.asarray(value, dtype=object)
    if raw.shape != shape:
        raise ValueError(f"{name} must have shape {shape}")
    return np.array([number(x, name) for x in raw.flat]).reshape(shape)


def parse_case(case):
    if not isinstance(case,dict):
        raise ValueError("input must be a JSON object")
    allowed = set(case) - {"spectrum","rtol"}
    if allowed not in ({"rotation"},{"coupling"},{"E"}):
        raise ValueError("choose one of rotation, coupling or E")
    s = matrix(case["spectrum"], (3,), "spectrum")
    if np.any(np.diff(s)<0):
        raise ValueError("spectrum must be nondecreasing")
    a = np.diag(s)
    tol = number(case.get("rtol",DEFAULT_RTOL),"rtol")
    if not (np.finfo(float).eps <= tol < 1):
        raise ValueError("rtol must be in [machine epsilon,1)")
    if "rotation" in case:
        rot = case["rotation"]
        if not isinstance(rot,dict) or set(rot)!={"plane","degrees"} or rot["plane"] not in ("12","23","13"):
            raise ValueError("rotation requires plane (12/23/13) and degrees")
        q = plane_rotation(rot["plane"],number(rot["degrees"],"degrees"))
        b = q@a@q.T
        b = (b+b.T)*.5
    elif "coupling" in case:
        arg = case["coupling"]
        if not isinstance(arg,dict) or set(arg)!={"strength","degrees"}:
            raise ValueError("coupling requires strength and degrees")
        val, deg = number(arg["strength"],"strength"), number(arg["degrees"],"degrees")
        if val<0 or not 0<=deg<=90:
            raise ValueError("coupling requires strength>=0 and degrees in [0,90]")
        b = a+coupling(val,deg)
    else:
        e = matrix(case["E"],(3,3),"E")
        if not np.array_equal(e,e.T):
            raise ValueError("E must be symmetric")
        b = a+e
    return a,b,tol


def analyze(case):
    a,b,tol = parse_case(case)
    lb,v = np.linalg.eigh(b)
    plane = v[:,:2] @ v[:,:2].T
    return {"input":case,"A":a.tolist(),"B":b.tolist(),"spectrum_B":lb.tolist(),
            "projector_B":plane.tolist(),"metrics":metrics(a,b,tol)}


def records():
    eta = .001
    for delta_ratio in (1e-5, .1, 1., 10.):
        for index in range(81):
            ratio = 2.0 ** (6-index/8)
            a = np.diag([1., 1.+eta*delta_ratio, 1.+eta*(delta_ratio+ratio)])
            for phi in range(0,91,15):
                yield {"inner_over_eta":delta_ratio,"outer_over_eta":ratio,"phi_deg":phi,
                       **metrics(a,a+coupling(eta,phi))}


def write_csv(path,rows):
    with path.open("x",newline="",encoding="utf-8") as f:
        out = csv.DictWriter(f,fieldnames=rows[0])
        out.writeheader()
        out.writerows(rows)


def boundaries(rows,threshold):
    out=[]
    for dr in (1e-5,.1,1.,10.):
        for phi in range(0,91,15):
            previous=None
            first=None
            missing=False
            for r in rows:
                if (r["inner_over_eta"],r["phi_deg"])!=(dr,phi):
                    continue
                if r["plane_deg"] is None:
                    missing=True
                    continue
                if r["plane_deg"]>threshold:
                    first=r["outer_over_eta"]
                    break
                previous=r["outer_over_eta"]
            out.append({"inner_over_eta":dr,"phi_deg":phi,"threshold_deg":threshold,
                        "first_above_ratio":first,"previous_ratio":previous,
                        **crossing(dr,phi,threshold,first,previous,missing)})
    return out


def sweep(dest,threshold):
    if not math.isfinite(threshold) or not 0<threshold<90:
        raise ValueError("threshold must lie strictly between 0 and 90 degrees")
    dest.mkdir(exist_ok=False)
    rows=list(records())
    write_csv(dest/"grid.csv",rows)
    write_csv(dest/"thresholds.csv",boundaries(rows,threshold))
    info={"rows":len(rows),"angle_threshold_deg":threshold,
          "python":sys.version.split()[0],"numpy":np.__version__,"scipy":scipy.__version__,
          "max_identity_error":max(r["identity_error"] for r in rows if r["plane_resolved"]),
          "unresolved_planes":sum(not r["plane_resolved"] for r in rows),
          "unresolved_axis_pairs":sum(not r["axes_resolved"] for r in rows)}
    if info["max_identity_error"]>2e-12:
        raise RuntimeError("projector identity failed")
    with (dest/"summary.json").open("x") as f:
        json.dump(info,f,indent=2)
    print(json.dumps(info,indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="op",required=True)
    single=sub.add_parser("case",help="read a custom scenario and show all measures")
    single.add_argument("input",type=Path)
    single.add_argument("--out",type=Path,help="save full JSON to a new file")
    run=sub.add_parser("sweep",help="run the registered grid")
    run.add_argument("directory",type=Path,help="a new output directory")
    run.add_argument("--threshold",type=float,default=5.)
    args=parser.parse_args()
    try:
        if args.op=="sweep":
            sweep(args.directory,args.threshold)
        else:
            result=analyze(json.loads(args.input.read_text()))
            report=json.dumps(result,indent=2,allow_nan=False)
            if args.out:
                with args.out.open("x") as f:
                    f.write(report+"\n")
            print(report)
    except (OSError,KeyError,ValueError,TypeError,OverflowError,np.linalg.LinAlgError) as e:
        parser.exit(2,f"invalid experiment: {e}\n")


if __name__=="__main__":
    main()
