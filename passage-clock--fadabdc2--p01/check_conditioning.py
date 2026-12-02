"""Exact path-tree controls, independent closed forms and seeded V3 replay."""
import argparse
from fractions import Fraction as F
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from conditioned import doob, experiment
from model import profiles, rational_bvp, transitions
from passage import write_table

ROOT = Path(__file__).resolve().parent


def first_exit_tree(left, right, horizon):
    """Explicitly branch on every prefix; stop immediately at either endpoint."""
    out = [F(0) for _ in range(horizon+1)]
    width = len(left)+1

    def visit(i, tick, mass):
        if i == width:
            out[tick] += mass
        elif i and tick < horizon:
            down, up = left[i-1], right[i-1]
            for step, chance in ((-1,down),(0,1-down-up),(1,up)):
                if chance:
                    visit(i+step,tick+1,mass*chance)

    visit(1,0,F(1))
    return out


def enumerate_controls(target):
    evidence = []
    for hold in (F(0), F(1,3)):
        # From 1 the two-move success probability is (1/4)(1/3); the
        # two-move return probability is (1/4)(2/3). Sum the geometric series.
        expected_u = F(1,10)
        expected_time = F(12,5)/(1-hold)
        law = dict(width=3,start=1,up=["1/4","1/3"],hold=hold)
        left, right = transitions(law)
        h, _, duration = profiles(left,right,rational_bvp)
        assert h[1] == expected_u and duration[1] == expected_time
        original = first_exit_tree(left,right,8)
        transformed = first_exit_tree(*doob(left,right,h),8)
        # Reject a kernel that simply reflects prohibited downward moves.
        reflected_left = [F(0),left[1]]
        reflected_right = [1-hold,right[1]]
        reflected = first_exit_tree(reflected_left, reflected_right,8)
        assert any(a != b for a,b in zip(transformed,reflected))
        for tick in range(1,9):
            assert original[tick] == expected_u*transformed[tick]
            evidence.append(dict(hold=str(hold),tick=tick,
                                 original_upper_mass=str(original[tick]),
                                 doob_upper_mass=str(transformed[tick]),
                                 reflected_upper_mass=str(reflected[tick])))
    write_table(target/"enumeration.csv", evidence)


def verify_conditioning():
    cfg = json.loads((ROOT/"study.json").read_text())
    with TemporaryDirectory() as temp:
        output = Path(temp)
        rows = experiment(cfg,output)
        enumerate_controls(output)
        for filename in ("conditioned-batches.csv","conditioned-summary.csv","enumeration.csv"):
            assert (output/filename).read_bytes() == (ROOT/"evidence"/filename).read_bytes(), filename
    for r in rows:
        if r["upper_t_se"] == 0:
            assert r["empirical_upper_t"] == float(F(r["exact_upper_t"]))
        else:
            assert abs(r["upper_t_z"]) <= 4, r
        if r["method"] == "reversed-drift":
            assert abs(r["u_z"]) <= 4, r
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-enumeration",type=Path)
    args = parser.parse_args()
    if args.export_enumeration:
        args.export_enumeration.mkdir(parents=True, exist_ok=True)
        enumerate_controls(args.export_enumeration)
    else:
        result = verify_conditioning()
        print(f"PASS: {len(result)} conditioned/control arms, exact path enumeration and V3 evidence replay")
