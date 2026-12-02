"""Compare loom reeds and print a centered, balanced sleying sheet."""
import argparse
import csv
import json
import math
import os
import sys
import tempfile
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

CM_PER_IN = Fraction(254, 100)
REED_UNITS = {"dents/in": 1, "dents/10cm": CM_PER_IN / 10}
SETT_UNITS = {"ends/in": 1, "ends/cm": CM_PER_IN}
WIDTH_UNITS = {"in": 1, "cm": 1 / CM_PER_IN}
SHEET_FIELDS = ["dent", "from_left", "load", "first_end", "last_end", "ends_done"]


def rational(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, str, Decimal)):
        raise ValueError(f"{field}: expected a positive number or fraction")
    try:
        number = Fraction(value)
    except (ValueError, OverflowError, ZeroDivisionError) as exc:
        raise ValueError(f"{field}: invalid number {value!r}") from exc
    if number <= 0:
        raise ValueError(f"{field}: must be positive")
    return number


def count(value, field):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{field}: expected a positive integer")
    return value


def unit_value(value, unit, factors, field):
    if not isinstance(unit, str) or unit not in factors:
        raise ValueError(f"{field}: supported units: {', '.join(factors)}")
    return rational(value, field) * factors[unit]


def object_fields(obj, allowed, required, where):
    if not isinstance(obj, dict):
        raise ValueError(f"{where}: expected an object")
    missing = set(required) - obj.keys()
    unknown = obj.keys() - set(allowed)
    if missing or unknown:
        raise ValueError(f"{where}: missing {sorted(missing)}, unknown {sorted(unknown)}")


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"repeated JSON key {key!r}")
        obj[key] = value
    return obj


@dataclass(frozen=True)
class Reed:
    name: str
    dpi: Fraction
    usable: int
    capacity: int


def read_job(path):
    doc = json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal,
                     object_pairs_hook=unique_keys)
    object_fields(doc, ("ends", "target", "reeds"), ("ends", "target", "reeds"), "job")
    ends = count(doc["ends"], "ends")
    target = doc["target"]
    object_fields(target, ("value", "unit"), ("value", "unit"), "target")
    epi = unit_value(target["value"], target["unit"], SETT_UNITS, "target")
    if not isinstance(doc["reeds"], list) or not doc["reeds"]:
        raise ValueError("reeds: expected at least one reed")
    reeds = []
    names = set()
    for i, item in enumerate(doc["reeds"], 1):
        where = f"reed {i}"
        required = ("name", "density", "unit", "max_per_dent")
        object_fields(item, (*required, "usable_dents", "width"), required, where)
        name = item["name"]
        if not isinstance(name, str) or not name.strip() or not name.isprintable() or name in names:
            raise ValueError(f"{where}: name must be printable, unique and nonblank")
        names.add(name)
        dpi = unit_value(item["density"], item["unit"], REED_UNITS, where)
        if ("width" in item) == ("usable_dents" in item):
            raise ValueError(f"{where}: supply exactly one of width or usable_dents")
        if "width" in item:
            width = item["width"]
            object_fields(width, ("value", "unit"), ("value", "unit"), where + " width")
            usable = math.floor(unit_value(width["value"], width["unit"], WIDTH_UNITS, where) * dpi)
            if usable == 0:
                raise ValueError(f"{where}: less than one full usable dent")
        else:
            usable = count(item["usable_dents"], where + " usable_dents")
        reeds.append(Reed(name, dpi, usable, count(item["max_per_dent"], where + " max_per_dent")))
    return ends, epi, reeds


@dataclass(frozen=True)
class Plan:
    reed: Reed
    dents: int
    epi: Fraction
    error: Fraction
    repeat: int
    first: int

    def rank(self):
        return self.error, self.repeat, self.dents, self.reed.name

    def record(self):
        return {"reed": self.reed.name, "dents_used": self.dents,
                "first_dent": self.first, "last_dent": self.first + self.dents - 1,
                "width_in": str(self.dents / self.reed.dpi),
                "actual_epi": str(self.epi), "error_epi": str(self.error),
                "repeat_dents": self.repeat, "usable_dents": self.reed.usable}


def plan_reed(ends, target, reed):
    minimum = (ends + reed.capacity - 1) // reed.capacity
    if minimum > reed.usable:
        return None
    ideal = ends * reed.dpi / target
    # Achieved EPI decreases strictly with dent count, so only the feasible
    # neighbours bracketing ideal can minimize absolute EPI error.
    neighbours = {max(minimum, min(reed.usable, d)) for d in (math.floor(ideal), math.ceil(ideal))}
    options = []
    for d in neighbours:
        epi = ends * reed.dpi / d
        options.append(Plan(reed, d, epi, abs(epi - target), d // math.gcd(ends, d),
                            1 + (reed.usable - d) // 2))
    return min(options, key=Plan.rank)


def instructions(ends, plan):
    prior = 0
    for i in range(1, plan.dents + 1):
        now = (2 * ends * i + plan.dents) // (2 * plan.dents)
        load = now - prior
        yield {"dent": plan.first + i - 1, "from_left": i, "load": load,
               "first_end": prior + 1 if load else None,
               "last_end": now if load else None, "ends_done": now}
        prior = now


def render(stream, fmt, ends, target, plans, rejected, selected):
    if fmt == "json":
        json.dump({"ends": ends, "target_epi": str(target), "ranked": [p.record() for p in plans],
                   "rejected": rejected, "selected": selected.reed.name if selected else None,
                   "sheet": list(instructions(ends, selected)) if selected else []},
                  stream, indent=2, ensure_ascii=False)
        stream.write("\n")
        return
    if fmt == "csv":
        writer = csv.DictWriter(stream, fieldnames=SHEET_FIELDS, lineterminator="\n")
        writer.writeheader()
        if selected:
            writer.writerows(instructions(ends, selected))
        return
    print(f"Warp: {ends} ends   Target: {target} ends/in", file=stream)
    for rank, p in enumerate(plans, 1):
        rec = p.record()
        print(f"{rank}. {p.reed.name}   {p.epi} EPI   error {p.error} EPI   "
              f"{rec['width_in']} in   {p.dents} dents   repeat {p.repeat}", file=stream)
    for reason in rejected:
        print(f"Unavailable: {reason['reed']}   capacity {reason['capacity_ends']} ends", file=stream)
    if selected:
        print(f"\nSley {selected.reed.name} from left; dent 1 = first usable dent.", file=stream)
        print("Dent     Ends              Load    Total", file=stream)
        for row in instructions(ends, selected):
            span = "SKIP"
            if row["load"]:
                span = str(row["first_end"])
                if row["load"] > 1:
                    span += f"–{row['last_end']}"
            print(f"{row['dent']:>4}     {span:<16}  {row['load']:>4}    {row['ends_done']:>5}", file=stream)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path, help="UTF-8 JSON warp specification")
    parser.add_argument("--reed", help="print this reed's plan (default: best ranked)")
    parser.add_argument("--format", choices=("text", "csv", "json"), default="text")
    parser.add_argument("-o", "--output", type=Path, help="save the result to a file")
    args = parser.parse_args(argv)
    tmp = None
    try:
        ends, target, reeds = read_job(args.job)
        plans = []
        rejected = []
        for reed in reeds:
            p = plan_reed(ends, target, reed)
            if p is None:
                rejected.append({"reed": reed.name, "capacity_ends": reed.usable * reed.capacity})
            else:
                plans.append(p)
        plans.sort(key=Plan.rank)
        selected = plans[0] if plans else None
        if args.reed is not None:
            selected = next((p for p in plans if p.reed.name == args.reed), None)
            if selected is None:
                raise ValueError(f"requested reed unavailable or unknown: {args.reed}")
        if args.output:
            if args.output.resolve() == args.job.resolve():
                raise ValueError("output path must differ from the input job")
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", delete=False,
                                             dir=args.output.parent) as fp:
                tmp = Path(fp.name)
                render(fp, args.format, ends, target, plans, rejected, selected)
            os.replace(tmp, args.output)
        else:
            render(sys.stdout, args.format, ends, target, plans, rejected, selected)
        if not plans:
            print("No reed can hold this warp within its per-dent limit.", file=sys.stderr)
            return 3
    except (OSError, ValueError) as exc:
        print(f"dent: {exc}", file=sys.stderr)
        return 2
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
