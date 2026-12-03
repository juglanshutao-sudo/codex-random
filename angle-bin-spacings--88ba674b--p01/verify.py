"""Check stored trial summaries via bisect, rerun every saved witness, and decode the plot."""
from bisect import bisect_left, bisect_right
import csv
import json
from math import comb, isclose
from pathlib import Path
from statistics import NormalDist

import numpy as np
from PIL import Image

from lab import replay, stream


def audit(root):
    run = root / "evidence/main"
    design = json.loads((run/"design.json").read_text())
    with (run/"summary.csv").open() as f:
        summary = {(int(r["n"]), int(r["k"]), r["law"], r["method"]): r for r in csv.DictReader(f)}
    checked = 0
    for n in design["n"]:
        for k in design["k"]:
            with np.load(run/f"n{n}-k{k}.npz") as data:
                a, b = data["continuous_null"].tolist(), data["rounded_null"].tolist()
                m = design["calibration_per_null"]
                assert len(a) == len(b) == m and a == sorted(a) and b == sorted(b)
                for law in design["laws"]:
                    nums = data[law].tolist()
                    assert len(nums) == design["trials_per_law"]
                    tie = stream(design["seed"], n, k, law+"_tie")
                    counts = [0, 0, 0]
                    for t, u in zip(nums, tie.random(len(nums)), strict=True):
                        left, right = bisect_left(b, t), bisect_right(b, t)
                        ranks = [m+1-bisect_left(a, t/k**2), m+1-left,
                                 m+1-right + int(u * (right-left+1))]
                        for i, rank in enumerate(ranks):
                            counts[i] += rank/(m+1) <= design["alpha"]
                    for key, c in zip(("continuous", "matched_conservative", "matched_randomized"), counts):
                        r = summary[n, k, law, key]
                        assert int(r["reject"]) == c and int(r["trials"]) == len(nums)
                        rate = c/len(nums)
                        assert isclose(float(r["rate"]), rate)
                        # Alternative Wilson expression using counts, not proportions.
                        z = NormalDist().inv_cdf(.975)
                        for sign, col in [(-1, "wilson_low"), (1, "wilson_high")]:
                            delta = z*(z*z + 4*c*(1-rate))**.5
                            bound = (2*c + z*z + sign*delta)/(2*(len(nums)+z*z))
                            assert isclose(float(r[col]), bound, abs_tol=1e-14)
                        checked += 1
    cases = sorted(run.glob("case-*.json"))
    for case in cases:
        replay(case)
    with Image.open(root/"evidence/main.png") as image:
        image.load()
        assert image.width > 1000 and image.height > 700
        size = image.size
    k, n = 8, 96
    onto = sum((-1)**j * comb(k, j) * (k-j)**n for j in range(k+1))
    return {"summary_rows": checked, "trial_scores": sum(int(r["trials"]) for r in summary.values())//3,
            "replayed_uniform_cases": len(cases), "decoded_png": size,
            "exact_probability_all_8_ticks_occupied_at_n96": onto / k**n}


if __name__ == "__main__":
    print(json.dumps(audit(Path(__file__).resolve().parent), indent=2))
