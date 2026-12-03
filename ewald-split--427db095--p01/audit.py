"""High-precision validation of cutoff bounds, policies and the full cancellation test."""
from argparse import ArgumentParser
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import mpmath as mp

from bounds import CONTROL
from budget import choices, recommend
from lattice import shells
from study import save_csv


def audit(out, digits):
    out.mkdir(exist_ok=True, parents=True)
    with mp.workdps(digits):
        @lru_cache(maxsize=None)
        def shell_masses(b, reciprocal):
            # Supply the actual binary64 beta to the multiprecision functions.
            beta = mp.mpf(b)
            partial = []
            for s, count in shells(CONTROL):
                if reciprocal:
                    if s % 8 == 3:
                        partial.append((s, 4*count*mp.exp(-mp.pi**2*s/(4*beta**2))/(mp.pi*s)))
                else:
                    t = mp.sqrt(s)
                    partial.append((s, count*(-1)**s * mp.erfc(beta*t)/t))
            return partial

        @lru_cache(maxsize=None)
        def signed_omissions(b, r, reciprocal):
            # All study radii have integer or half-integer values.
            return mp.fsum(v for s, v in shell_masses(b, reciprocal) if s > r*r)

        rows = list(choices())
        records, ratios = [], []
        minimum_margin = mp.inf
        for row in rows:
            dr = signed_omissions(row.b, row.R, False)
            dk = signed_omissions(row.b, row.K, True)
            total = abs(dr + dk)
            absolute = abs(dr) + abs(dk)
            norm = absolute/total if total else mp.inf
            upper_r, upper_k = mp.mpf(str(row.real_upper)), mp.mpf(str(row.k_upper))
            if abs(dr) > upper_r or abs(dk) > upper_k:
                raise ArithmeticError(f"bound exceeded: {row}")
            minimum_margin = min(minimum_margin, (upper_r+upper_k)/absolute)
            ratios.append(norm)
            records.append(dict(b=row.b, R=row.R, K=row.K, cost=row.cost,
                                signed_real=mp.nstr(dr, 30), signed_k=mp.nstr(dk, 30),
                                absolute_net=mp.nstr(total, 30), component_sum=mp.nstr(absolute, 30),
                                cancellation_ratio=mp.nstr(norm, 30), total_upper=str(row.total_upper)))
        save_csv(out / "audit.csv", records)
        imax = max(range(len(rows)), key=ratios.__getitem__)
        lines = [f"Precision {digits} decimal digits, all {len(rows)} configurations, control sphere {CONTROL}.",
                 f"Both side bounds held for {len(records)} pairs of measured finite tails.",
                 "Minimum upper-bound/observed component-sum ratio: " + mp.nstr(minimum_margin, 26),
                 "Maximum cancellation ratio: " + mp.nstr(ratios[imax], 16) +
                 f" at (b,R,K)=({rows[imax].b},{rows[imax].R},{rows[imax].K}); " +
                 f"rows at least ten = {sum(n >= 10 for n in ratios)}."]
        for row in records:
            if (row["b"], row["R"], row["K"]) in ((1.4, 4, 4.5), (1.2, 5, 4.5)):
                lines.append(f'{row["cost"]} terms: |signed net truncation| = {row["absolute_net"]}')
        for cap, tolerance in [(100, "1e-8"), (300, "1e-8"), (1000, "1e-16"), (0, "1e-8")]:
            lines += ["", recommend(rows, cap, Decimal(tolerance))]
        summary = "\n".join(lines) + "\n"
        (out / "audit.txt").write_text(summary, encoding="utf-8")
        return summary


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--digits", type=int, default=70, choices=range(40, 121), metavar="40..120")
    args = parser.parse_args()
    print(audit(args.out, args.digits), end="")
