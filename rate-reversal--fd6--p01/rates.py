"""Exact-mass standardization of binary-event strata, with bounded missing rates."""
import csv
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Cell:
    events: int
    total: int

    def __post_init__(self):
        if not 0 <= self.events <= self.total:
            raise ValueError("expected 0 <= events <= total")

    @property
    def rate(self):
        return F(self.events, self.total) if self.total else None


@dataclass(frozen=True)
class Row:
    stratum: str
    weight: F
    a: Cell
    b: Cell


COLUMNS = ("stratum", "weight", "a_events", "a_total", "b_events", "b_total")


def load_table(stream):
    reader = csv.DictReader(stream)
    if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(COLUMNS):
        raise ValueError("required columns: " + ",".join(COLUMNS))
    rows = []
    seen = set()
    for fields in reader:
        try:
            if None in fields or None in fields.values():
                raise ValueError("incorrect number of columns")
            name = fields["stratum"].strip()
            if not name or name in seen:
                raise ValueError("stratum must be nonempty and unique")
            weight = F(fields["weight"])
            if weight < 0:
                raise ValueError("negative target weight")
            cells = [Cell(int(fields[g+"_events"]), int(fields[g+"_total"])) for g in "ab"]
            rows.append(Row(name, weight, *cells))
            seen.add(name)
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"line {reader.line_num}: {exc}") from exc
    if not any(row.weight for row in rows):
        raise ValueError("at least one positive target weight required")
    return rows


def sign(x):
    return "positive" if x > 0 else "negative" if x < 0 else "zero"


def certificate(low, high):
    if low > 0 or high < 0 or low == high:
        return sign(low)
    return "abstain"


def audit(rows):
    weight_sum = sum(row.weight for row in rows)
    totals = [sum(getattr(row, g).total for row in rows) for g in "ab"]
    events = [sum(getattr(row, g).events for row in rows) for g in "ab"]
    crude = [F(e, n) if n else None for e, n in zip(events, totals)]
    crude_diff = crude[0] - crude[1] if None not in crude else None
    complete = all(row.a.total and row.b.total for row in rows)
    low = high = within = composition = F(0)
    strata = []
    differences = []
    witnesses = {"lower": [], "upper": []}
    for row in rows:
        weight = row.weight / weight_sum
        a, b = row.a.rate, row.b.rate
        endpoints = []
        for label, default_a, default_b in (("lower", 0, 1), ("upper", 1, 0)):
            endpoint = []
            for group, rate, default in (("a", a, default_a), ("b", b, default_b)):
                if rate is None:
                    witnesses[label].append({"stratum": row.stratum, "group": group, "rate": default})
                    rate = default
                endpoint.append(rate)
            endpoints.append(weight * (endpoint[0] - endpoint[1]))
        low += endpoints[0]
        high += endpoints[1]
        item = {"stratum": row.stratum, "target_share": weight, "a_rate": a, "b_rate": b,
                "lower_contribution": endpoints[0], "upper_contribution": endpoints[1]}
        if complete:
            p, q = F(row.a.total, totals[0]), F(row.b.total, totals[1])
            rate_effect = (p + q) * (a - b) / 2
            mix_effect = (p - q) * (a + b) / 2
            within += rate_effect
            composition += mix_effect
            differences.append(a - b)
            item.update(a_sample_share=p, b_sample_share=q, rate_effect=rate_effect,
                        composition_effect=mix_effect)
        strata.append(item)
    reversal = None
    if complete:
        reversal = all(d * crude_diff < 0 for d in differences)
    return {"estimand": "standardized binary-rate difference, A minus B",
            "strata": strata, "standardized": {"lower": low, "upper": high,
            "sign": certificate(low, high), "attaining_missing_rates": witnesses},
            "crude": {"a": crude[0], "b": crude[1], "difference": crude_diff},
            "kitagawa": {"within": within, "composition": composition} if complete else None,
            "strict_simpson_reversal": reversal}
