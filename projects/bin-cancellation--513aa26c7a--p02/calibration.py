"""Exact, event-count based calibration certificates for an aggregated forecast."""
import csv
import random
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import accumulate


@dataclass(frozen=True)
class Stratum:
    p: F
    n: int
    events: int

    @property
    def residual(self):
        return self.events - self.n * self.p


def load_table(path):
    totals = {}
    with open(path, newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames is None or set(reader.fieldnames) != {"p", "n", "events"} or len(reader.fieldnames) != 3:
            raise ValueError("expected exactly the CSV columns p,n,events")
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("wrong field count")
                p, n, events = F(row["p"]), int(row["n"]), int(row["events"])
                if not (0 <= p <= 1 and n > 0 and 0 <= events <= n):
                    raise ValueError("require 0 <= p <= 1, n > 0 and 0 <= events <= n")
            except (ValueError, ZeroDivisionError) as error:
                raise ValueError(f"CSV line {reader.line_num}: {error}") from error
            old_n, old_events = totals.get(p, (0, 0))
            totals[p] = (old_n + n, old_events + events)
    if not totals:
        raise ValueError("need at least one data row")
    return [Stratum(p, *totals[p]) for p in sorted(totals)]


def choose_edges(rows, *, width=None, edges=None, quantiles=None):
    if edges is not None:
        result = [F(token.strip()) for token in edges.split(",")]
        if len(result) < 2 or result[0] != 0 or result[-1] != 1 or any(a >= b for a, b in zip(result, result[1:])):
            raise ValueError("edges must increase strictly from 0 to 1")
        return result
    if quantiles is not None:
        if not 1 <= quantiles <= 10000:
            raise ValueError("quantile count must be between 1 and 10000")
        # Cut after the stratum that reaches each target rank. Ties stay intact.
        # Several ranks may select the same gap, or reach the final stratum.
        prefix = list(accumulate(row.n for row in rows))
        gaps = {bisect_left(prefix, F(j * prefix[-1], quantiles)) for j in range(1, quantiles)}
        return [F(0)] + [(rows[i].p + rows[i+1].p)/2 for i in sorted(gaps) if i+1 < len(rows)] + [F(1)]
    step = F(width if width is not None else "0.1")
    if not F(1, 10000) <= step <= 1:
        raise ValueError("width must be between 1/10000 and 1")
    return [j * step for j in range(-(-1 // step))] + [F(1)]


def bin_ids(rows, edges):
    # All interior edges belong to the interval to their right; p=1 is included.
    return [min(bisect_right(edges, row.p) - 1, len(edges) - 2) for row in rows]


def certificate(rows, edges):
    total = sum(row.n for row in rows)
    bins = [dict(index=i, left=left, right=right, n=0, events=0,
                 expected=F(0), pos=F(0), neg=F(0)) for i, (left, right) in enumerate(zip(edges, edges[1:]))]
    strata = []
    brier_sum = F(0)
    for row, index in zip(rows, bin_ids(rows, edges)):
        signed = row.residual
        bucket = bins[index]
        bucket["n"] += row.n
        bucket["events"] += row.events
        bucket["expected"] += row.n * row.p
        bucket["pos"] += max(signed, 0)
        bucket["neg"] += max(-signed, 0)
        brier_sum += row.events * (1-row.p)**2 + (row.n-row.events) * row.p**2
        strata.append(dict(index=index, p=row.p, n=row.n, events=row.events,
                           signed_events=signed, fine=abs(signed)/total))
    for bucket in bins:
        pos, neg, n = bucket["pos"], bucket["neg"], bucket["n"]
        bucket.update(p_mean=bucket["expected"]/n if n else None,
                      rate=F(bucket["events"], n) if n else None,
                      fine=(pos+neg)/total, coarse=abs(pos-neg)/total,
                      cancelled=2*min(pos, neg)/total)
    scores = {key: sum(b[key] for b in bins) for key in ("fine", "coarse", "cancelled")}
    scores.update(brier=brier_sum/total, n=total, events=sum(row.events for row in rows))
    return strata, bins, scores


def simulate_null(rows, edges, reps, seed):
    """Independent Bernoulli draws conditional on the observed forecast schedule."""
    total = sum(row.n for row in rows)
    ids = bin_ids(rows, edges)
    expected = [r.n * r.p for r in rows]
    rng = random.Random(seed)
    for rep in range(1, reps+1):
        amounts = [F(0)] * (len(edges)-1)
        fine = F(0)
        counts = []
        for row, group, mean in zip(rows, ids, expected):
            if row.p in (0, 1):
                k = row.n if row.p == 1 else 0
            else:
                k = sum(rng.randrange(row.p.denominator) < row.p.numerator for _ in range(row.n))
            counts.append(k)
            residual = k - mean
            amounts[group] += residual
            fine += abs(residual)
        fine /= total
        coarse = sum(map(abs, amounts))/total
        yield dict(rep=rep, events_by_stratum="|".join(map(str, counts)), fine=fine,
                   coarse=coarse, cancelled=fine-coarse)


def write_csv(path, rows):
    rows = iter(rows)
    first = next(rows)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(first), lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)
