"""Export actual ordered contour, sampled winding, and independent scoring."""
import argparse
import csv
import json
import math
from pathlib import Path

from nyquist import METHODS, Loop, estimate, reference_result, score, turn


def table(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def process(spec, out, methods=("fixed","adaptive")):
    loop = Loop.build(spec["numerator"], spec["denominator"])
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    if not isinstance(spec["gains"], list) or not spec["gains"]:
        raise ValueError("expected nonempty gains list")
    for i, k in enumerate(spec["gains"]):
        for method in methods:
            result, path = estimate(loop, k, spec["omega_min"], spec["radius"], spec["budget"], method)
            file = f"gain-{i:02}-{method}.csv"
            points = []
            angle = 0.
            for j, (part, s, f, reflected) in enumerate(path):
                if j:
                    angle += turn(path[j-1][2], f)
                points.append(dict(index=j, part=part, reflected=int(reflected), s_re=s.real, s_im=s.imag,
                                   f_re=f.real, f_im=f.imag, l_re=f.real-1, l_im=f.imag,
                                   accumulated_turns=angle/(2*math.pi)))
            table(out/file, points, ["index","part","reflected","s_re","s_im","f_re","f_im","l_re","l_im","accumulated_turns"])
            truth, ground_status = reference_result(loop, k)
            rows.append(dict(**result, reference_z=truth, reference_status=ground_status,
                             outcome=score(result, truth, ground_status), contour=file))
    table(out/"summary.csv", rows, list(rows[0]))
    (out/"input.json").write_text(json.dumps(spec, indent=2)+"\n")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--methods", nargs="+", choices=METHODS, default=["fixed","adaptive"])
    args = parser.parse_args()
    try:
        for row in process(json.loads(args.input.read_text()), args.out, args.methods):
            print(f"{row['method']:8s} K={row['gain']:.7g} status={row['status']:17s} Z_est={row['z_est']} Z_raw={row['z_raw']} Z_ref={row['reference_z']} ref_status={row['reference_status']} outcome={row['outcome']} calls={row['evaluations']}")
    except (KeyError, ValueError, OverflowError, ArithmeticError) as e:
        parser.exit(2, f"input or numerical range error: {e}\n")
