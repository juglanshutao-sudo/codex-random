"""Audit declared alternative conformations in a small-molecule CIF."""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from cifsites import read_blocks

D = Decimal
MISSING = {".", "?", None}
NUMBER = re.compile(r"([+-]?(?:\d+(?:\.\d*)?|\.\d+))(?:\((\d+)\))?(?:[Ee]([+-]?\d+))?(?:\((\d+)\))?")
ZERO, ONE = D(0), D(1)


def quantity(raw):
    m = NUMBER.fullmatch(raw or "")
    if not m or (m[2] and m[4]):
        return None
    exponent = int(m[3] or "0")
    if abs(exponent) > 100 or len(raw) > 65:
        return None
    value = D(m[1] + "e" + str(exponent))
    places = len(m[1].partition(".")[2])
    su = D((m[2] or m[4] or "0") + "e" + str(exponent - places))
    return value, su


def validate_plan(plan, blocks):
    """Resolve every requested block, label and assembly before returning results."""
    if not isinstance(plan, dict) or set(plan) - blocks.keys():
        raise ValueError("relations must map existing block names to objects")
    for name, rules in plan.items():
        if not isinstance(rules, dict) or set(rules) - {"assignments", "complete"}:
            raise ValueError(f"{name}: unknown relation option")
        for key in ("assignments", "complete"):
            entries = rules.get(key, {})
            if not isinstance(entries, dict):
                raise ValueError(f"{name}: {key} must be an object")
            for item, ids in entries.items():
                if (not item or item in MISSING or not isinstance(ids, list) or len(ids) < 2
                    or not all(isinstance(v, str) and v and v not in MISSING for v in ids)
                    or (key == "assignments" and len(ids) != 2)
                    or (key == "complete" and len(set(ids)) != len(ids))):
                    raise ValueError(f"{name}: invalid {key} entry {item!r}")


def group_result(gid, sites):
    readings = [quantity(s["occupancy"]) for s in sites]
    result = {"id": gid, "sites": sites, "value": None, "su_envelope": None}
    if any(x is None or not ZERO <= x[0] <= ONE for x in readings):
        return dict(result, status="unknown_or_invalid_occupancy")
    distinct = {v for v, _ in readings}
    if len(distinct) > 1:
        overlap = max(v-u for v, u in readings) <= min(v+u for v, u in readings)
        return dict(result, status="different_values_overlapping_su" if overlap else "different_values")
    v, u = readings[0][0], max(u for _, u in readings)
    return dict(result, status="same_value", value=str(v), su_envelope=str(u))


def assembly_result(aid, members, issues, complete, tolerance):
    groups = [group_result(g, sites) for g, sites in members.items()]
    result = {"id": aid, "groups": groups, "complete_declaration": complete,
              "total": None, "sum_su_envelope": None}
    observed = set(members)
    reasons = []
    if complete is not None and set(complete) != observed:
        reasons.append("declared_groups_do_not_match_observed")
    if issues:
        reasons.append("unresolved_assembly_sites")
    if any(g.startswith("-") for g in members):
        reasons.append("special_position_needs_symmetry")
    if len(groups) < 2:
        reasons.append("fewer_than_two_groups")
    if any(g["value"] is None for g in groups):
        reasons.append("group_has_no_single_value")
    if reasons:
        return dict(result, status="review", reasons=reasons)
    total = sum(D(g["value"]) for g in groups)
    envelope = sum(D(g["su_envelope"]) for g in groups)
    delta = total - ONE
    if abs(delta) <= tolerance:
        status = "matches_declared_total" if complete else "observed_sum_near_one"
    elif abs(delta) <= envelope + tolerance:
        status = "review_uncertainty"
    elif delta > 0:
        status = "overfilled"
    else:
        status = "underfilled" if complete else "review_possible_vacancy_or_missing_group"
    return dict(result, total=str(total), sum_su_envelope=str(envelope), status=status, reasons=[])


def block_result(block, rows, rules, tolerance):
    assignments, complete = rules.get("assignments", {}), rules.get("complete", {})
    counts = Counter(tags["label"].value for _, tags in rows if "label" in tags)
    if missing := set(assignments) - counts.keys():
        raise ValueError(f"{block}: relation refers to absent labels {sorted(missing)}")
    parts, issues, common = {}, [], []
    bad_assemblies = set()
    ordered = 0
    for start, tags in rows:
        data = {k: t.value for k, t in tags.items()}
        label, occ = data.get("label"), data.get("occupancy")
        assembly, group = data.get("disorder_assembly"), data.get("disorder_group")
        site = {"label": label, "line": start, "occupancy": occ, "assembly": assembly, "group": group,
                "field_lines": {k: t.line for k, t in tags.items()}}
        if label in assignments:
            a, g = assignments[label]
            if counts[label] != 1 or (assembly not in MISSING and a != assembly) or (group not in MISSING and g != group):
                raise ValueError(f"{block} line {start}: ambiguous or conflicting assignment for {label}")
            assembly, group = a, g
            site["assignment"] = [a, g]
        numeric = quantity(occ)
        fully_occupied = numeric is not None and numeric[0] == ONE
        if assembly not in MISSING:
            members = parts.setdefault(assembly, defaultdict(list))
        if label in MISSING or counts[label] != 1:
            reason = "missing_or_duplicate_label"
        elif assembly not in MISSING and group not in MISSING:
            members[group].append(site)
            continue
        elif group in {None, "."} and assembly != "?" and fully_occupied:
            if assembly in MISSING:
                ordered += 1
            else:
                common.append(site)
            continue
        elif assembly in MISSING and group not in MISSING:
            reason = "group_without_assembly"
        elif occ in MISSING or numeric is None or not ZERO <= numeric[0] <= ONE:
            reason = "unknown_or_invalid_occupancy"
        else:
            reason = "unassigned_site"
        issues.append(dict(site, reason=reason))
        if assembly not in MISSING:
            bad_assemblies.add(assembly)
    if unknown := set(complete) - parts.keys():
        raise ValueError(f"{block}: unknown complete assembly {sorted(unknown)}")
    assemblies = [assembly_result(a, members, a in bad_assemblies, complete.get(a), tolerance)
                  for a, members in parts.items()]
    return {"name": block, "site_count": len(rows), "ordered_full_count": ordered,
            "full_sites_without_group": common, "assemblies": assemblies, "unresolved_sites": issues}


def audit(text, relations=None, tolerance=D("0.001")):
    blocks = read_blocks(text)
    plan = {} if relations is None else relations
    validate_plan(plan, blocks)
    if not tolerance.is_finite() or not ZERO <= tolerance < ONE:
        raise ValueError("tolerance must be finite and in [0,1)")
    results = [block_result(name, rows, plan.get(name, {}), tolerance) for name, rows in blocks.items() if rows]
    review = any(b["unresolved_sites"] or any(a["status"] not in {"observed_sum_near_one", "matches_declared_total"}
                 for a in b["assemblies"]) for b in results)
    return {"tolerance": str(tolerance), "needs_review": review, "blocks": results}


def display(report):
    for block in report["blocks"]:
        print(f"data_{block['name']}  •  {block['site_count']} atom rows, {block['ordered_full_count']} ungrouped full sites")
        for a in block["assemblies"]:
            print(f"  Assembly {a['id']}  {a['status']}  sum={a['total'] or '—'}")
            for g in a["groups"]:
                atoms = ", ".join(f"{s['label']}={s['occupancy']}@{s['field_lines'].get('occupancy',s['line'])}" for s in g["sites"])
                print(f"    Group {g['id']}  {g['status']}  {atoms}")
            if a["reasons"]:
                print("    " + ", ".join(a["reasons"]))
        for s in block["full_sites_without_group"]:
            print(f"  line {s['line']}  {s['label']}  full occupancy without group in {s['assembly']}")
        for s in block["unresolved_sites"]:
            print(f"  line {s['line']}  {s['label']}  {s['reason']}  occupancy={s['occupancy']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cif", type=Path)
    parser.add_argument("--relations", type=Path, help="JSON declarations by data-block and atom label")
    parser.add_argument("--tolerance", default="0.001", help="absolute allowance for the nominal sum")
    parser.add_argument("--json", action="store_true", help="emit structured report to stdout")
    parser.add_argument("--strict", action="store_true", help="return exit code 1 if the report needs review")
    args = parser.parse_args()
    try:
        t = quantity(args.tolerance)
        if t is None or t[1] != 0:
            raise ValueError("invalid absolute tolerance")
        plan = json.loads(args.relations.read_text()) if args.relations else {}
        report = audit(args.cif.read_text(encoding="utf-8-sig"), plan, t[0])
    except (ValueError, OSError) as exc:
        parser.exit(2, f"seats: {exc}\n")
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        display(report)
    return int(args.strict and report["needs_review"])


if __name__ == "__main__":
    sys.exit(main())
