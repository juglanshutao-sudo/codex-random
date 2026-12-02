"""Compare original unequal triangle with joint equilibrium and independent unit-load work."""
import csv
import json
import math
import sys
from pathlib import Path

from lattice import ModelError, solve


def joints(x, h, span, fx, fy):
    right = (h*fx - x*fy)/span
    left = -fy-right
    lengths = (span, math.hypot(x,h), math.hypot(span-x,h))
    return ((span-x)*right/h, -left*lengths[1]/h, -right*lengths[2]/h), lengths


def virtual_forces(x, h, span, load, members):
    forces, lengths = joints(x, h, span, *load)
    displacement = []
    for direction in ((1.,0.), (0.,1.)):
        virtual, _ = joints(x,h,span,*direction)
        displacement.append(math.fsum(n*f*l/(m["E"]*m["A"])
                                      for n,f,l,m in zip(virtual,forces,lengths,members)))
    return forces, displacement


def rel(result, oracle):
    error = max(abs(a-b) for a,b in zip(result,oracle))
    return error/max(abs(b) for b in oracle)


def main():
    template = Path(__file__).resolve().parent/"examples"/"three_joint.json"
    rows = csv.writer(sys.stdout, lineterminator="\n")
    rows.writerow(["height_m","E_multiplier","case","status","condition","relative_force_error",
                   "relative_apex_displacement_error","abs_moment_residual_Nm"])
    for h in (3.,1.,.3,.03,.003,.0003,.00003,.000003,.0000003,.00000003,0.):
        for scale in (1e-6,1.,1e6):
            data = json.loads(template.read_text())
            data["nodes"]["C"][1] = h
            for member in data["members"].values():
                member["E"] *= scale
            try:
                result = solve(data)
            except ModelError as exc:
                kind = exc.detail["kind"]
                assert kind == ("ill_conditioned" if h else "mechanism")
                assert h < 1e-5
                for case in data["cases"]:
                    rows.writerow([h,scale,case,kind,"","","",""])
                continue
            assert h > 0
            for case, solved in result["cases"].items():
                forces, displacement = virtual_forces(2.,h,6.,data["cases"][case]["C"],
                                                       data["members"].values())
                d_err = rel(solved["displacement_m"]["C"],displacement)
                f_err = rel(solved["axial_N"].values(),forces)
                if h >= .003:
                    assert max(d_err,f_err) < 1e-8, (h,case,f_err,d_err)
                rows.writerow([h,scale,case,result["warning"] or "ok",result["condition_Kff"],
                               f_err,d_err,abs(solved["moment_residual_Nm"])])


if __name__ == "__main__":
    main()
