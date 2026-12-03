"""Enumerate exact constant-acceleration trajectories with the supplied speed bounds."""
import argparse
import json
import math
from fractions import Fraction as F
from pathlib import Path


def trajectories(case, extra_tick):
    t0,t1,t2 = case["times"]
    a, b = t1-t0, t2-t0
    if not 0 < a < b or not t0 <= extra_tick <= t2:
        raise ValueError("ticks must be strictly increasing; extra tick must be within the span")
    y0,y1,y2 = [F(str(y)) for y in case["angles"]]
    lo,hi = [F(str(v)) for v in case["window"]]
    if not lo < hi or not all(0 <= y < 1 for y in [y0,y1,y2]):
        raise ValueError("expected an increasing speed window and angles in [0,1)")
    branches = []
    for n1 in range(math.ceil(lo*a-(y1-y0)),math.ceil(hi*a-(y1-y0))):
        for n2 in range(math.ceil(lo*b-(y2-y0)),math.ceil(hi*b-(y2-y0))):
            first_mean, mean = (y1-y0+n1)/a,(y2-y0+n2)/b
            accel = 2*(mean-first_mean)/(b-a)
            initial = first_mean-accel*a/2
            final = initial+accel*b
            if min(initial,final) < lo or max(initial,final) >= hi:
                continue
            def position(t):
                return y0+initial*t+accel*t*t/2
            branches.append(dict(initial_speed=str(initial), final_speed=str(final),
                                 acceleration=str(accel), mean_speed=str(mean), displacement=str(mean*b),
                                 lifts_from_first=[n1,n2], readings=[str(position(t)%1) for t in [0,a,b]],
                                 extra_reading=str(position(extra_tick-t0)%1)))
    return dict(assumptions=["exact absolute angles", "constant acceleration",
                             "instantaneous speed stays in half-open input window"],
                extra_tick=extra_tick, branch_count=len(branches), branches=branches)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case",type=Path)
    parser.add_argument("--extra-tick",type=int,required=True)
    args = parser.parse_args()
    try:
        case = json.loads(args.case.read_text(),parse_float=F)
        print(json.dumps(trajectories(case,args.extra_tick),indent=2))
    except (OSError,ValueError,KeyError,TypeError) as error:
        parser.exit(2,f"trajectory error: {error}\n")


if __name__ == "__main__":
    main()
