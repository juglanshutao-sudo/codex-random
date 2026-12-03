"""80-digit block oracle and optional 90-digit general symmetric oracle."""
import argparse
import json
from decimal import Decimal, localcontext

import numpy as np

from certificate import verified_ratio
from experiment import analyze


def block(case):
    result = analyze(case)
    b = result["B"]
    m = result["metrics"]
    with localcontext() as ctx:
        ctx.prec = 80
        d = Decimal(b[2][2]) - Decimal(b[1][1])
        t = 2 * Decimal(b[1][2])
        # The cosine of twice the rotation of the highest axis of the stored B.
        expected = ((1 - d/(d*d + t*t).sqrt()) / 2).sqrt()
        if m["plane_resolved"]:
            assert abs(m["projector_norm"] - float(expected)) < 2e-13
            for key in ("sin_bound","ritz_sin_bound","certificate_sin_upper"):
                if m[key] is not None:
                    assert Decimal(m[key]) >= expected, (case, key, m[key], expected)
            p = np.array(result["projector_B"])
            assert abs(np.linalg.norm(np.diag([1.,1.,0.])-p,2)-m["projector_norm"]) < 2e-15
    return {"case":case,"oracle_sin":str(expected),
            **{k:m[k] for k in ("plane_resolved","projector_norm","cross_ratio_estimate",
                                  "certificate_sin_upper","sin_bound","ritz_sin_bound")}}


def general():
    import mpmath as mp
    mp.mp.dps = 90
    rng = np.random.default_rng(163430)
    checked = certified = classic = ritz = 0
    max_angle_error = 0.
    for shift in (-1.,0.,1.):
        for gap in (1e-14, 1e-12, 1e-8, .1):
            for _ in range(12):
                g = rng.normal(size=(3,3))
                e = .2*gap*(g+g.T)
                case = {"spectrum":[shift,shift+gap,shift+2*gap],"E":e.tolist()}
                result = analyze(case)
                m = result["metrics"]
                if not m["plane_resolved"]:
                    continue
                b = mp.matrix(result["B"])
                _, v = mp.eigsy(b)
                expected = mp.sqrt(v[0,2]**2+v[1,2]**2)
                checked += 1
                max_angle_error = max(max_angle_error,abs(float(expected)-m["projector_norm"]))
                for key in ("certificate_sin_upper","sin_bound","ritz_sin_bound"):
                    upper = m[key]
                    if upper is not None:
                        assert mp.mpf(upper) >= expected, (case,key,upper,expected)
                certified += int(m["certificate_sin_upper"] is not None)
                classic += int(m["sin_bound"] is not None)
                ritz += int(m["ritz_sin_bound"] is not None)
    return {"mpmath":mp.__version__,"decimal_digits":90,"seed":163430,"total":144,
            "resolved":checked,"certificates":certified,"cross_bounds":classic,
            "ritz_bounds":ritz,"max_projector_error":max_angle_error}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--general", action="store_true",help="also use mpmath for 144 full 3x3 matrices")
    args = parser.parse_args()
    cases = []
    for offset in (-1.,0.,1.):
        for gap in (1e-14,1e-12,1e-8):
            for degree in (30.,70.,89.):
                cases.append(block({"spectrum":[offset,offset+gap,offset+2*gap],
                                    "rotation":{"plane":"23","degrees":degree}}))
    # The review cases should supply informative, non-vacuous certified bounds.
    for case in cases:
        if case["case"]["spectrum"][0]==1. and case["case"]["rotation"]["degrees"]==70:
            assert case["sin_bound"] is not None and case["sin_bound"] < .941
    assert verified_ratio(.2,.3) is None and verified_ratio(.2,None) is None
    report = {"binary64_block_oracles":cases}
    if args.general:
        report["general"]=general()
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    main()
