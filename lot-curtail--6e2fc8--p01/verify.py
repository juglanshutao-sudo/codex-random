"""Independent ordered-lot oracle; halts on first discrepancy."""
import json
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import comb

from baseline import accepted
from curtail import MODES, distribution


def certificate(limit=8):
    rows = []
    for lot in range(1, limit + 1):
        plan_count = path_count = 0
        for defects in range(lot + 1):
            words = list(combinations(range(lot), defects))
            for n in range(lot + 1):
                for c in range(n + 1):
                    totals = {m: Counter() for m in MODES}
                    for positions in words:
                        bad = [i + 1 for i in positions if i < n]
                        good = [i + 1 for i in range(n) if i not in positions]
                        fixed = "accept" if len(bad) <= c else "reject"
                        reject_hit = bad[c] if len(bad) > c else n + 1
                        need = n - c
                        accept_hit = (0 if need == 0 else
                                      good[need - 1] if len(good) >= need else n + 1)
                        enabled = {"fixed": (), "reject-only": ((reject_hit, "reject"),),
                                   "accept-only": ((accept_hit, "accept"),),
                                   "both": ((accept_hit, "accept"), (reject_hit, "reject"))}
                        for mode, hits in enabled.items():
                            time, out = min((*hits, (n, fixed)))
                            if out != fixed:
                                raise AssertionError((lot, positions, n, c, mode))
                            totals[mode][time, out] += 1
                        path_count += 1
                    for m in MODES:
                        calc = distribution(lot, defects, n, c, m)
                        truth = {k: Fraction(v, comb(lot, defects)) for k, v in totals[m].items()}
                        if truth != calc or sum(calc.values()) != 1:
                            raise AssertionError((lot, defects, n, c, m, calc, truth))
                        pa = sum(w for (_, out), w in calc.items() if out == "accept")
                        if pa != accepted(lot, defects, n, c):
                            raise AssertionError(("OC", lot, defects, n, c, m))
                    plan_count += 1
        rows.append({"N": lot, "parameter_sets": plan_count, "ordered_lot_cases": path_count})
    return {"N_max": limit, "modes": list(MODES), "by_N": rows,
            "joint_distributions_compared": sum(r["parameter_sets"] * 4 for r in rows),
            "path_decisions_compared": sum(r["ordered_lot_cases"] * 4 for r in rows),
            "mismatches": 0}


if __name__ == "__main__":
    print(json.dumps(certificate(), indent=2))
