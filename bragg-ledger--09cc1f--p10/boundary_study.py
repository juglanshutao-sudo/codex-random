"""Review-driven extension. CLI and protocol from V1 retain their original definitions."""
import argparse
import csv
import json
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from bragg import Cell, record, reflections
from diamond_symmetry import POINTS, eighth_amplitude, little_group, operations, orbit, transform
from experiment import compressed_table


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def symmetry(out):
    # Independent geometry: start from the four A-sublattice sites; take one
    # midpoint for each of the four nearest tetrahedral bonds per A site.
    bond_points = {
        tuple((x+s) % 8 for x, s in zip(a, step))
        for a in product((0, 4), repeat=3) if sum(a) % 8 == 0
        for step in product((-1, 1), repeat=3) if step[0]*step[1]*step[2] == 1
    }
    assert set(orbit((1,1,1))) == bond_points and len(bond_points) == 16
    assert len(operations()) == 192
    for r, t in operations():
        assert {transform(r,t,p) for p in bond_points} == bond_points
    proof, spectra, phases = [], [], []
    for hkl in [(2,0,0),(2,2,2)]:
        fixed = list(little_group(hkl))
        for r,t,k in fixed:
            proof.append(dict(hkl=str(hkl), signed_axes=str(r), shift_in_eighths=str(t),
                              phase_residue_mod_8=k))
        for p in sorted(bond_points):
            phases.append(dict(hkl=str(hkl), xyz_in_eighths=str(p),
                               phase_residue_mod_8=sum(n*x for n,x in zip(hkl,p)) % 8))
        point_f = eighth_amplitude(hkl, POINTS)
        bond_f = eighth_amplitude(hkl, bond_points)
        assert point_f == (0,0,0,0)
        forced = any(k for _,_,k in fixed)
        if hkl == (2,0,0):
            assert forced and bond_f == (0,0,0,0) and len(fixed) == 32
        else:
            assert not forced and bond_f == (0,0,-16,0) and len(fixed) == 24
        spectra.append(dict(hkl=str(hkl), point_F=point_f, fixing=len(fixed),
                            nontrivial_phase=sum(k!=0 for _,_,k in fixed), bond_F=bond_f))
    write_csv(out/"symmetry-operations.csv", proof)
    write_csv(out/"bond-phases.csv", phases)
    return spectra


def ultra(out):
    # Include exact zero, numerically tiny genuine weak amplitude, and the
    # nonzero signal paired with catastrophic weight cancellation.
    cases = {
        "I-mono": Cell("I", (((0,0,0), Q(1)),)),
        "F-diamond": Cell("F", (((0,0,0),Q(1)),((1,1,1),Q(1)))),
        "P-weak-1e-16": Cell("P", (((0,0,0),Q(1)),((2,0,0),1+Q(1,10**16)))),
    }
    thresholds = [Q(10)**-n for n in (6,24,28,30,32,34,36,40)] + [Q(0)]
    bounds = (1,3,5)
    keys = ("case","h","k","l","category","relative","direct_relative")
    groups = []
    with compressed_table(out/"ultra-raw.csv.gz", keys) as writer:
        for name, model in cases.items():
            counts = Counter()
            for g in reflections(max(bounds)):
                row = record(model,g,thresholds[0])
                writer.writerow({"case":name, **{k:row[k] for k in keys[1:]}})
                exact_zero = row["category"] != "allowed"
                for tau in thresholds:
                    exact_call = row["relative"] <= tau
                    float_call = row["direct_relative"] <= tau
                    flags = (exact_call != float_call, exact_zero and not float_call,
                             not exact_zero and float_call, exact_zero and not exact_call,
                             not exact_zero and exact_call)
                    for limit in bounds:
                        if max(map(abs,g)) <= limit:
                            for i, flag in enumerate(flags):
                                counts[limit,tau,i] += flag
            for limit in bounds:
                for tau in thresholds:
                    names = ("disagree","float_fn","float_fp","exact_fn","exact_fp")
                    groups.append(dict(case=name,limit=limit,threshold=tau,rows=(2*limit+1)**3-1,
                                       **{key:counts[limit,tau,i] for i,key in enumerate(names)}))
    write_csv(out/"ultra-thresholds.csv", groups)
    bcc = record(cases["I-mono"],(1,0,0),Q(10)**-40)
    assert bcc["exact_threshold_zero"] == 1 and bcc["float_threshold_zero"] == 0
    return {"raw_rows":len(cases)*1330, "threshold_groups":len(groups),
            "I100_relative":str(bcc["relative"]), "I100_direct_relative":bcc["direct_relative"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("evidence"))
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    result = dict(symmetry=symmetry(args.out), ultra=ultra(args.out))
    report=json.dumps(result,indent=2)+"\n"
    (args.out/"boundary.json").write_text(report,encoding="utf-8")
    print(report,end="")
