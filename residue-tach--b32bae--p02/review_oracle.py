"""Independent high-precision checks: closed-form boundary scores and direct phasor maxima."""
import json
from pathlib import Path

import mpmath as mp

from tach import fit


def verify():
    cases = json.loads(Path("examples/review-cases.json").read_text())
    # Evaluate the reference from the decimal literals, independent of the fitting code.
    m = mp.mp.clone()
    m.dps = 88
    report = {}
    for name,case in cases.items():
        t = case["times"]
        y = [m.mpf(str(x)) for x in case["angles"]]
        def score(v):
            return abs(sum(m.exp(2j*m.pi*(reading-v*tick)) for reading,tick in zip(y,t)))
        lo,hi = [m.mpf(str(x)) for x in case["window"]]
        result = fit(case)
        item = {k:result[k] for k in ["status","best_speeds","gap_log_likelihood"]}
        if name.startswith("valley") or name == "peak_excluded":
            if name.startswith("valley"):
                def analytic(v):
                    return abs(1+2*m.cos(8*m.pi*v))
            else:
                analytic = score
            endpoints = [analytic(v) for v in [lo,hi]]
            signs = [int(m.sign(m.diff(analytic,lo+(hi-lo)*j/8))) for j in range(1,8)]
            assert all(s == signs[0] for s in signs)
            expected = "unique_peak" if signs[0] < 0 else "unattained_upper_limit"
            assert result["status"] == expected
            if expected == "unique_peak":
                assert result["best_speeds"] == [case["window"][0]]
            else:
                assert result["best_speeds"] == []
                assert result["upper_limit"]["speed"] == case["window"][1]
            item.update(reference_endpoint_scores=[m.nstr(x,50) for x in endpoints],
                        reference_slope_signs=signs, expected_status=expected)
        else:
            # Differentiate the direct profile numerically; seed the two measured peaks.
            roots = [m.findroot(lambda v:m.diff(score,v),(c-m.mpf(".003"),c+m.mpf(".003")))
                     for c in [m.mpf("-.122"),m.mpf(".122")]]
            gap = (score(roots[0])-score(roots[1]))*case["kappa"]
            item.update(reference_peaks=[m.nstr(x,55) for x in roots],
                        reference_log_gap=m.nstr(gap,55))
            assert abs(float(gap)-result["gap_log_likelihood"]) < 1e-11
            assert (len(result["best_speeds"]) == 2 if name == "exact_reflection"
                    else result["best_speeds"][0] < 0)
        report[name] = item
    return report


if __name__ == "__main__":
    print(json.dumps(verify(),indent=2))
