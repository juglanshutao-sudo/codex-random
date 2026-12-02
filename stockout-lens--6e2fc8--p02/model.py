"""Single-period integer-demand model. Rows are observed (sales, inventory cap)."""
from collections import Counter
from fractions import Fraction
import csv
import math


def nearest_rank(values, level):
    ordered = sorted(values)
    if not ordered or not 0 < level < 1:
        raise ValueError("nonempty data and 0 < level < 1 required")
    return ordered[math.ceil(level * len(ordered)) - 1]


def fit(rows, level):
    if not rows or not 0 < level < 1:
        raise ValueError("nonempty observations and 0 < level < 1 required")
    exact, censored = Counter(), Counter()
    for sales, cap in rows:
        if type(sales) is not int or type(cap) is not int or not 0 <= sales <= cap:
            raise ValueError("sales and cap must be integers with 0 <= sales <= cap")
        counts = censored if sales == cap else exact
        counts[sales] += 1
    remaining = len(rows)
    survival = Fraction(1)
    path, order = [], None
    for t in sorted(exact.keys() | censored.keys()):
        # Cap t only reveals D >= t. Those rows cannot resolve the hazard at t.
        risk = remaining - censored[t]
        if risk:
            survival *= Fraction(risk - exact[t], risk)
        cdf = 1 - survival
        path.append(dict(t=t, risk=risk, exact=exact[t], censored=censored[t], cdf=str(cdf)))
        if order is None and cdf >= level:
            order = t
        remaining = risk - exact[t]
    # Every sold-out day can have any latent integer demand >= its sale.
    # The kth order statistic is monotone in each of these completions.
    rank = math.ceil(level * len(rows))
    lower = nearest_rank([sales for sales, _ in rows], level)
    sorted_exact = sorted(exact.elements())
    upper = sorted_exact[rank - 1] if rank <= len(sorted_exact) else None
    return dict(n=len(rows), sold_out=sum(censored.values()), naive=lower,
                sample_quantile_bounds=dict(rank=rank, lower=lower, upper=upper),
                km=order, status="crossed" if order is not None else "unreached",
                final_cdf=str(1-survival), risk_table=path)


def read_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if sorted(reader.fieldnames or []) != ["cap", "sales"]:
            raise ValueError("expected CSV columns sales,cap")
        rows = []
        for row in reader:
            try:
                if None in row:
                    raise ValueError()
                sale, cap = int(row["sales"]), int(row["cap"])
                if not 0 <= sale <= cap:
                    raise ValueError()
            except (ValueError, TypeError):
                raise ValueError(f"line {reader.line_num}: expected integers 0 <= sales <= cap") from None
            rows.append((sale, cap))
    return rows


def loss(order, demand, short, over):
    return short * max(0, demand - order) + over * max(0, order - demand)
