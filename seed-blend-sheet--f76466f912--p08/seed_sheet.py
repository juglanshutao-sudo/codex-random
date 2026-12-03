#!/usr/bin/env python3
"""Offline pure live seed weigh sheet, Python 3.9+ standard library."""
import argparse
import hashlib
import json
import re
import sys
from decimal import Decimal, getcontext
from pathlib import Path

getcontext().prec = 80
ZERO = Decimal(0)
NUMBER = re.compile(r"(0|[1-9][0-9]{0,9})(\.[0-9]{1,6})?\Z")


class SheetError(ValueError):
    pass


def fields(obj, required, optional, path):
    if not isinstance(obj, dict):
        raise SheetError(f"{path}: expected an object")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise SheetError(f"{path}: missing {sorted(missing)}; unknown {sorted(extra)}")


def array(value, path, empty=False):
    if not isinstance(value, list) or (not empty and not value):
        raise SheetError(f"{path}: expected {'an' if empty else 'a nonempty'} array")
    return value


def label(value, path):
    if not isinstance(value, str) or not value.strip() or not value.isprintable() or value != value.strip():
        raise SheetError(f"{path}: expected printable text without surrounding whitespace")
    return value


def number(value, path, positive=False, percent=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)) or not NUMBER.fullmatch(str(value)):
        raise SheetError(f"{path}: use a nonnegative decimal (at most 10 whole and 6 fractional digits)")
    result = Decimal(value)
    if (positive and not result) or (percent and result > 100):
        raise SheetError(f"{path}: outside allowed range")
    return result


def fixed(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def pairs(pairs_in):
    data = {}
    for key, value in pairs_in:
        if key in data:
            raise SheetError(f"duplicate JSON field: {key}")
        data[key] = value
    return data


def read_lot(lot, index, step, credit):
    path = f"lots[{index}]"
    fields(lot, ("id", "tag", "mode", "purity_basis", "stock_bulk", "components"), ("draw_bulk",), path)
    lot_id = label(lot["id"], path + ".id")
    source = label(lot["tag"], path + ".tag")
    if lot["purity_basis"] != "whole_lot_bulk":
        raise SheetError(f"{path}.purity_basis: enter each pure seed percentage of the full bulk lot")
    stock = number(lot["stock_bulk"], path + ".stock_bulk")
    mode = lot["mode"]
    if mode not in ("fixed", "topup") or (mode == "fixed") != ("draw_bulk" in lot):
        raise SheetError(f"{path}: fixed requires draw_bulk; topup omits draw_bulk")
    draw = number(lot.get("draw_bulk", 0), path + ".draw_bulk")
    if draw > stock or draw % step:
        raise SheetError(f"{path}.draw_bulk: exceeds available bulk or is off scale grid")
    parts, seen = [], set()
    for j, part in enumerate(array(lot["components"], path + ".components")):
        loc = f"{path}.components[{j}]"
        keys = ("purity_pct", "germ_pct", "hard_pct", "dormant_pct")
        fields(part, ("species", *keys), (), loc)
        species = label(part["species"], loc + ".species")
        if species in seen:
            raise SheetError(f"{loc}: repeat species in lot")
        seen.add(species)
        purity, germ, hard, dormant = (number(part[k], loc + "." + k, percent=True) for k in keys)
        if germ + hard + dormant > 100:
            raise SheetError(f"{loc}: disjoint germination, hard and dormant classes exceed 100%")
        viable = germ + (hard if credit["hard"] else ZERO) + (dormant if credit["dormant"] else ZERO)
        parts.append(dict(species=species, purity_pct=purity, germ_pct=germ, hard_pct=hard,
                          dormant_pct=dormant, credited_pct=viable, pls_fraction=purity * viable / 10000))
    if sum(p["purity_pct"] for p in parts) > 100:
        raise SheetError(f"{path}: component purity exceeds 100% of bulk")
    if mode == "topup" and len(parts) != 1:
        raise SheetError(f"{path}: automatic topup requires a single labelled species")
    return dict(id=lot_id, tag=source, mode=mode, stock_bulk=stock, planned_bulk=draw,
                purity_basis="whole_lot_bulk", components=parts, input_position=index + 1)


def plan(doc):
    fields(doc, ("job", "mass_unit", "area_unit", "area", "scale_step", "credit", "targets", "lots"), (), "plan")
    job = label(doc["job"], "job")
    mass = doc["mass_unit"]
    area_unit = doc["area_unit"]
    if mass not in ("kg", "lb") or area_unit not in ("ha", "ac"):
        raise SheetError("mass_unit must be kg or lb and area_unit must be ha or ac")
    area = number(doc["area"], "area", positive=True)
    step = number(doc["scale_step"], "scale_step", positive=True)
    credit = doc["credit"]
    fields(credit, ("hard", "dormant"), (), "credit")
    if any(type(value) is not bool for value in credit.values()):
        raise SheetError("credit.hard and credit.dormant must be JSON booleans")
    desired, target_rows = {}, []
    for i, target in enumerate(array(doc["targets"], "targets")):
        path = f"targets[{i}]"
        fields(target, ("species",), ("pls_total", "pls_per_area"), path)
        species = label(target["species"], path + ".species")
        if species in desired or ("pls_total" in target) == ("pls_per_area" in target):
            raise SheetError(f"{path}: supply one unique species and exactly one target basis")
        key = "pls_total" if "pls_total" in target else "pls_per_area"
        value = number(target[key], path + "." + key)
        desired[species] = value if key == "pls_total" else area * value
        target_rows.append({"species": species, "basis": key, "value": value})
    lots, ids = [], set()
    for i, entry in enumerate(array(doc["lots"], "lots", empty=True)):
        lot = read_lot(entry, i, step, credit)
        if lot["id"] in ids:
            raise SheetError(f"lots[{i}].id: duplicate lot {lot['id']}")
        ids.add(lot["id"])
        lots.append(lot)
    delivered = dict.fromkeys(desired, ZERO)
    topup_tails = {}
    lots.sort(key=lambda item: item["mode"] == "topup")
    for lot in lots:
        draw = lot["planned_bulk"]
        reason = "fixed_draw"
        if lot["mode"] == "topup":
            part = lot["components"][0]
            species = part["species"]
            deficit = max(ZERO, desired.get(species, ZERO) - delivered.get(species, ZERO))
            one_step = step * part["pls_fraction"]
            if not deficit:
                reason = "no_deficit"
            elif not one_step:
                reason = "zero_credited_yield"
            else:
                count, rem = divmod(deficit, one_step)
                needed_steps = count + int(bool(rem))
                available_steps = lot["stock_bulk"] // step
                draw = step * min(needed_steps, available_steps)
                reason = "target_covered"
                if available_steps < needed_steps:
                    full_yield = lot["stock_bulk"] * part["pls_fraction"]
                    if full_yield >= deficit:
                        reason = "scale_limited"
                    elif lot["stock_bulk"] % step:
                        reason = "stock_and_scale_limited"
                    else:
                        reason = "stock_limited"
            lot["deficit_before_topup_pls"] = deficit
        lot.update(planned_bulk=draw, left_bulk=lot["stock_bulk"] - draw, reason=reason)
        lot["substep_tail_bulk"] = lot["left_bulk"] % step
        for part in lot["components"]:
            species = part["species"]
            part["contribution_pls"] = draw * part["pls_fraction"]
            part["remaining_pls"] = lot["left_bulk"] * part["pls_fraction"]
            part["substep_tail_pls"] = lot["substep_tail_bulk"] * part["pls_fraction"]
            if lot["mode"] == "topup":
                topup_tails[species] = topup_tails.get(species, ZERO) + part["substep_tail_pls"]
            delivered[species] = delivered.get(species, ZERO) + part["contribution_pls"]
    results = []
    for species, amount in delivered.items():
        goal = desired.get(species, ZERO)
        short = max(ZERO, goal - amount)
        grid_short = min(short, topup_tails.get(species, ZERO))
        results.append(dict(species=species, requested=species in desired, target_pls=goal,
                            supplied_pls=amount, short_pls=short, scale_short_pls=grid_short,
                            stock_short_pls=short - grid_short,
                            extra_pls=max(ZERO, amount - goal)))
    return dict(job=job, mass_unit=mass, area_unit=area_unit, area=area, scale_step=step,
                credit=credit, target_inputs=target_rows, lots=lots, species=results,
                status="short" if any(row["short_pls"] for row in results) else "covered")


def write_text(report):
    u = report["mass_unit"]
    f = fixed
    print(f'{report["job"]}  |  {report["status"].upper()}  |  {f(report["area"])} {report["area_unit"]}')
    print(f'Scale {f(report["scale_step"])} {u}  |  Credit germination + hard={report["credit"]["hard"]} + dormant={report["credit"]["dormant"]}')
    print(f'Input SHA-256 {report["input_sha256"]}')
    print(f'\nLOT WEIGHTS ({u} bulk); fixed draws before single-species top-ups')
    for lot in report["lots"]:
        print(f'{lot["id"]}  WEIGH {f(lot["planned_bulk"])}  |  stock {f(lot["stock_bulk"])}  left {f(lot["left_bulk"])}  [{lot["reason"]}]')
        print(f'  leftover below one scale division: {f(lot["substep_tail_bulk"])} {u} bulk')
        print(f'  tag {lot["tag"]}')
        for p in lot["components"]:
            print(f'  {p["species"]}: {f(p["purity_pct"])}% pure × {f(p["credited_pct"])}% credited × {f(lot["planned_bulk"])} = {f(p["contribution_pls"])} {u} PLS')
            print(f'    left {f(p["remaining_pls"])} {u} PLS, including {f(p["substep_tail_pls"])} in the sub-division tail')
    print(f'\nSPECIES BALANCE ({u} PLS)')
    for row in report["species"]:
        note = "" if row["requested"] else "  [off-target component]"
        print(f'{row["species"]}  target {f(row["target_pls"])}  supplied {f(row["supplied_pls"])}  short {f(row["short_pls"])}  extra {f(row["extra_pls"])}{note}')
        if row["short_pls"]:
            print(f'  shortfall breakdown: {f(row["stock_short_pls"])} {u} PLS beyond eligible stock + {f(row["scale_short_pls"])} {u} PLS due to scale divisions')


def compare_policies(doc, selected):
    """Replay each independent contract policy against the original lot stocks."""
    reports = []
    for hard, dormant in ((False, False), (True, False), (False, True), (True, True)):
        credit = {"hard": hard, "dormant": dormant}
        active = credit == doc["credit"]
        report = selected if active else plan(dict(doc, credit=credit))
        reports.append(dict(report, selected=active, input_sha256=selected["input_sha256"]))
    return dict(job=selected["job"], mass_unit=selected["mass_unit"],
                scale_step=selected["scale_step"], input_sha256=selected["input_sha256"],
                selected_credit=selected["credit"], selected_status=selected["status"],
                scenarios=reports)


def write_comparison(comparison):
    print(f'{comparison["job"]}  |  FOUR LABEL-CREDIT SCENARIOS')
    unit = comparison["mass_unit"]
    print(f'Independent runs of the same stocks at scale step {fixed(comparison["scale_step"])} {unit}.')
    print(f'Input SHA-256 {comparison["input_sha256"]}')
    for report in comparison["scenarios"]:
        marker = " [selected contract]" if report["selected"] else ""
        credit = report["credit"]
        print(f'\nHard={credit["hard"]}  dormant={credit["dormant"]}  {report["status"].upper()}{marker}')
        for lot in report["lots"]:
            print(f'  {lot["id"]}: weigh {fixed(lot["planned_bulk"])} {unit} bulk, left {fixed(lot["left_bulk"])} {unit}')
        for row in report["species"]:
            print(f'  {row["species"]} ({unit} PLS): target {fixed(row["target_pls"])}'
                  f'  supplied {fixed(row["supplied_pls"])}  short {fixed(row["short_pls"])}'
                  f'  extra {fixed(row["extra_pls"])}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON plan")
    parser.add_argument("--json", action="store_true", help="emit a complete decimal-string audit ledger")
    parser.add_argument("--compare-policies", action="store_true",
                        help="compare all four hard/dormant policies on identical stocks; exit code follows the input contract")
    args = parser.parse_args()
    try:
        content = args.input.read_bytes()
        data = json.loads(content.decode("utf-8"), object_pairs_hook=pairs, parse_float=Decimal)
        result = plan(data)
        result["input_sha256"] = hashlib.sha256(content).hexdigest()
        payload = compare_policies(data, result) if args.compare_policies else result
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False, default=fixed))
        elif args.compare_policies:
            write_comparison(payload)
        else:
            write_text(result)
        return 3 if result["status"] == "short" else 0
    except (OSError, ValueError, UnicodeError) as exc:
        print(f"invalid sheet: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
