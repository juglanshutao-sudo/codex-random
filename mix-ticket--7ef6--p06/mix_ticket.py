"""Build a pair of scale-ready production tickets using exact rational arithmetic."""
import argparse
from decimal import Decimal
from fractions import Fraction as F
import json
from pathlib import Path
import re
import sys


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate field or ingredient: {key}")
        result[key] = value
    return result


def fields(obj, expected, where):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        raise ValueError(f"{where} requires exactly these fields: {', '.join(expected)}")


def name(value):
    if not isinstance(value, str) or not value.strip() or value.strip() != value or not value.isprintable():
        raise ValueError("names must be printable, nonempty text with no surrounding spaces")
    return value


def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, Decimal, str)) or not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,8})?", str(value)):
        raise ValueError(f"{label} must be a nonnegative decimal (max 12 integer and 8 decimal digits)")
    return F(str(value))


def blend(obj, label):
    if not isinstance(obj, dict):
        raise ValueError(f"{label} must be a mapping of ingredient names to percentages")
    return {name(k): number(v, k) for k, v in obj.items()}


def exact(x):
    """Render finite decimals exactly, and repeating quantities as fractions."""
    x = F(x)
    den = x.denominator
    places = []
    for prime in (2, 5):
        n = 0
        while den % prime == 0:
            den //= prime
            n += 1
        places.append(n)
    if den != 1:
        return str(x)
    digits = max(places)
    if not digits:
        return str(x.numerator)
    scaled = str(abs(x.numerator) * 10**digits // x.denominator).zfill(digits + 1)
    return ("-" if x < 0 else "") + scaled[:-digits] + "." + scaled[-digits:]


def build(recipe, pieces, piece_g, increment):
    fields(recipe, ("name", "flours_pct", "water_pct", "additions_pct", "preferment"), "recipe")
    title = name(recipe["name"])
    if not isinstance(pieces, int) or isinstance(pieces, bool) or not 1 <= pieces <= 10**12:
        raise ValueError("pieces must be a positive integer of at most one trillion")
    piece = number(piece_g, "piece weight")
    step = number(increment, "scale increment")
    if not piece or not step:
        raise ValueError("piece weight and scale increment must be positive")
    flours = blend(recipe["flours_pct"], "flours_pct")
    extras = blend(recipe["additions_pct"], "additions_pct")
    keys = [k.casefold() for k in [*flours, *extras, "Water"]]
    if len(set(keys)) != len(keys):
        raise ValueError("use distinct flour and addition names; Water is reserved")
    if sum(flours.values()) != 100 or any(v == 0 for v in flours.values()):
        raise ValueError("positive flour shares must sum to 100")
    hydration = number(recipe["water_pct"], "water_pct")
    pref = recipe["preferment"]
    fields(pref, ("flour_pct", "hydration_pct"), "preferment")
    share = number(pref["flour_pct"], "preferment flour_pct") / 100
    pref_h = number(pref["hydration_pct"], "preferment hydration_pct")
    if share > 1 or share * pref_h > hydration:
        raise ValueError("preferment would require more flour or water than the entire batch")
    target = pieces * piece
    flour = 100 * target / (100 + hydration + sum(extras.values()))
    stage_rows = []
    for stage, factor, water_pct in (("preferment", share, share * pref_h),
                                      ("final", 1-share, hydration-share*pref_h)):
        stage_rows.extend((stage, k, "flour", flour*pct*factor/100) for k, pct in flours.items())
        stage_rows.append((stage, "Water", "water", flour*water_pct/100))
    stage_rows.extend(("final", k, "addition", flour*pct/100) for k, pct in extras.items())
    quotas = [row[3] / step for row in stage_rows]
    units = [max(int(x), int(x > 0)) for x in quotas]
    batch_units = int(target/step + F(1, 2))
    if not batch_units:
        raise ValueError("batch rounds to zero scale units; select a finer increment")
    minimum = sum(units)
    if minimum > batch_units:
        raise ValueError(f"recipe cannot be weighed on this scale: {batch_units} units available; "
                         f"the positive rows and quota floors require at least {minimum} units "
                         f"({exact(minimum*step)} g at these quotas). Use a finer scale.")
    if batch_units < pieces:
        raise ValueError(f"cannot divide {batch_units} scale units into {pieces} positive pieces; use a finer scale")
    eligible = [i for i, q in enumerate(quotas) if units[i] < q]
    rank = sorted(eligible, key=lambda i: quotas[i]-units[i], reverse=True)
    for i in rank[:batch_units-sum(units)]:
        units[i] += 1
    rows = []
    actual = {"flour": F(0), "water": F(0)}
    pref_mass = F(0)
    pref_water = F(0)
    pref_flour = F(0)
    warnings = []
    for (stage, ingredient, kind, ideal), count in zip(stage_rows, units):
        if not ideal:
            continue
        mass = count * step
        if kind in actual:
            actual[kind] += mass
        if stage == "preferment":
            pref_mass += mass
            if kind == "flour":
                pref_flour += mass
            elif kind == "water":
                pref_water += mass
        rows.append(dict(stage=stage, ingredient=ingredient, kind=kind, units=count,
                         weigh_g=exact(mass), ideal_g=exact(ideal), delta_g=exact(mass-ideal)))
    if not actual["flour"]:
        raise ValueError("no flour survives rounding; use a finer scale")
    mass = batch_units*step
    if mass != target:
        warnings.append("Requested batch is off the scale grid. Ticket uses the nearest batch weight (half up).")
    if (mass/pieces/step).denominator != 1:
        warnings.append("Equal pieces of the realized mean weight cannot all be weighed on this scale.")
    lower, heavier_count = divmod(batch_units, pieces)
    division = [dict(count=pieces-heavier_count, piece_g=exact(lower*step))]
    if heavier_count:
        division.append(dict(count=heavier_count, piece_g=exact((lower+1)*step)))
    return dict(name=title, pieces=pieces, piece_g=exact(piece), scale_g=exact(step),
                target_g=exact(target), actual_g=exact(mass), residual_g=exact(mass-target),
                realized_piece_mean_g=exact(mass/pieces), division=division,
                minimum_row_units=minimum, row_absolute_error_g=exact(sum(abs(n-q)*step for n,q in zip(units,quotas))),
                preferment_water_pct=exact(pref_h) if pref_flour else None,
                realized_preferment_water_pct=exact(100*pref_water/pref_flour) if pref_flour else None, transfer_g=exact(pref_mass),
                final_additions_g=exact(mass-pref_mass), water_pct=exact(hydration),
                realized_water_pct=exact(100*actual["water"]/actual["flour"]), rows=rows, warnings=warnings)


def render(ticket, stage):
    t = ticket
    lines = [f"{t['name']}  |  {t['pieces']} pieces × {t['piece_g']} g  |  scale {t['scale_g']} g"]
    for part in ("preferment", "final"):
        if stage not in ("all", part):
            continue
        lines += ["", "PREFERMENT • total flour and water in build" if part == "preferment" else "FINAL MIX • fresh additions"]
        for row in t["rows"]:
            if row["stage"] == part:
                lines.append(f"[ ] {row['weigh_g']:>9} g   {row['ingredient']}    (rounding Δ {float(F(row['delta_g'])):+.3f} g)")
        if part == "preferment":
            if t["realized_preferment_water_pct"] is not None:
                realized = float(F(t["realized_preferment_water_pct"]))
                lines.append(f"Build hydration {realized:.3f}%  |  formula {t['preferment_water_pct']}%")
            lines.append(f"Complete build: {t['transfer_g']} g. Credit any seed flour/water against these lines.")
        else:
            lines.extend([f"Fresh additions: {t['final_additions_g']} g",
                          f"[ ] Transfer complete preferment once: {t['transfer_g']} g"])
            division = " + ".join(f"{group['count']} × {group['piece_g']} g" for group in t["division"])
            lines.append(f"Divide: {division}")
    lines += ["", f"Batch {t['actual_g']} g  |  target {t['target_g']} g  |  difference {t['residual_g']} g",
              f"Realized hydration {float(F(t['realized_water_pct'])):.3f}%  |  formula {t['water_pct']}%"]
    lines.append(f"Sum of absolute line errors: {float(F(t['row_absolute_error_g'])):.3f} g")
    return "\n".join(lines + [f"CHECK: {w}" for w in t["warnings"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("formula", type=Path, help="recipe JSON, e.g. examples/country.json")
    parser.add_argument("--pieces", required=True, type=int, help="number of dough pieces")
    parser.add_argument("--piece-g", required=True, help="requested unbaked weight per piece, grams")
    parser.add_argument("--scale-g", default="1", help="scale increment in grams (default 1)")
    parser.add_argument("--stage", choices=("all", "preferment", "final"), default="all", help="select a printable text ticket")
    parser.add_argument("--json", action="store_true", help="full machine-readable ticket with exact quantities")
    args = parser.parse_args()
    try:
        if args.json and args.stage != "all":
            raise ValueError("--stage selects text tickets; use --json alone for the full audit")
        recipe = json.loads(args.formula.read_text(encoding="utf-8"), parse_float=str, object_pairs_hook=unique_pairs)
        ticket = build(recipe, args.pieces, args.piece_g, args.scale_g)
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"mix-ticket: {exc}\n")
    print(json.dumps(ticket, indent=2, ensure_ascii=False) if args.json else render(ticket, args.stage))


if __name__ == "__main__":
    main()
