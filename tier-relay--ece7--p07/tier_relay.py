"""Trace each ELAN annotation back to its first alignable ancestor."""
import argparse
import csv
import json
import os
import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

FIELDS = ("source", "source_row", "tier", "participant", "id", "value", "kind",
          "parent_id", "previous_id", "sibling_rank", "group_size", "chain",
          "root_id", "root_tier", "begin_slot", "end_slot", "begin", "end",
          "unit", "timing", "issues")


def unique(table, key, item, label):
    if not key or key in table:
        raise ValueError(f"missing or duplicate {label}: {key!r}")
    table[key] = item


def read_eaf(path):
    root = ET.parse(path).getroot()
    if root.tag != "ANNOTATION_DOCUMENT":
        raise ValueError("expected an unqualified EAF ANNOTATION_DOCUMENT")
    header = root.find("HEADER")
    if header is None or root.find("TIME_ORDER") is None:
        raise ValueError("missing HEADER or TIME_ORDER")
    unit = header.get("TIME_UNITS", "milliseconds")
    if unit not in {"milliseconds", "PAL-frames", "NTSC-frames"}:
        raise ValueError(f"unsupported TIME_UNITS: {unit!r}")
    slots, tiers, nodes = {}, {}, {}
    for slot in root.findall("./TIME_ORDER/TIME_SLOT"):
        key = slot.get("TIME_SLOT_ID", "").strip(" \r\n\t")
        unique(slots, key, slot.get("TIME_VALUE"), "TIME_SLOT_ID")
    for tier in root.findall("TIER"):
        name = tier.get("TIER_ID")
        unique(tiers, name, tier.attrib, "TIER_ID")
        for ann in tier.findall("ANNOTATION"):
            if len(ann) != 1 or ann[0].tag not in {"ALIGNABLE_ANNOTATION", "REF_ANNOTATION"}:
                raise ValueError(f"invalid ANNOTATION wrapper in {name!r}")
            element = ann[0]
            for key in ("ANNOTATION_ID","ANNOTATION_REF","PREVIOUS_ANNOTATION","TIME_SLOT_REF1","TIME_SLOT_REF2"):
                if key in element.attrib:
                    # XSD ID/IDREF collapse XML whitespace. Valid names contain no interior spaces.
                    element.set(key, element.get(key).strip(" \r\n\t"))
            value = element.find("ANNOTATION_VALUE")
            if value is None:
                raise ValueError(f"missing ANNOTATION_VALUE in {name!r}")
            unique(nodes, element.get("ANNOTATION_ID"), (name, element), "ANNOTATION_ID")
    return tiers, nodes, slots, unit


def sibling_orders(nodes):
    """Rank only complete predecessor chains inside (tier, direct parent) groups."""
    groups = defaultdict(list)
    for aid, (tier, element) in nodes.items():
        if element.tag == "REF_ANNOTATION":
            groups[tier, element.get("ANNOTATION_REF")].append(aid)
    result = {}
    for members in groups.values():
        pool = set(members)
        after = {}
        heads = []
        issues = set()
        for aid in members:
            prev = nodes[aid][1].get("PREVIOUS_ANNOTATION")
            if prev is None:
                heads.append(aid)
            elif prev not in pool:
                issues.add("previous_outside_group")
            elif prev in after:
                issues.add("previous_branch")
            else:
                after[prev] = aid
        if len(heads) > 1:
            issues.add("multiple_order_heads")
        ranks = {}
        if not issues:
            cursor = heads[0] if heads else None
            while cursor and cursor not in ranks:
                ranks[cursor] = len(ranks) + 1
                cursor = after.get(cursor)
            if len(ranks) != len(members):
                issues.add("previous_cycle")
        for aid in members:
            result[aid] = (None if issues else ranks[aid], len(members), sorted(issues))
    return result


def slot_value(slot_id, slots, side, issues):
    if slot_id not in slots:
        issues.append(f"{side}_slot_missing")
        return None
    raw = slots[slot_id]
    if raw is None:
        issues.append(f"{side}_time_unassigned")
        return None
    digits = raw.strip().removeprefix("+")
    if not re.fullmatch(r"[0-9]+", digits):
        issues.append(f"{side}_time_invalid")
        return None
    digits = digits.lstrip("0") or "0"
    if len(digits) > 10 or int(digits) > 4294967295:
        issues.append(f"{side}_time_invalid")
        return None
    return int(digits)


def trace(aid, tiers, nodes, slots):
    chain, seen, issues = [], set(), []
    root_id = None
    cursor = aid
    while True:
        chain.append(cursor)
        if cursor in seen:
            issues.append("reference_cycle")
            break
        seen.add(cursor)
        tier, element = nodes[cursor]
        if element.tag == "ALIGNABLE_ANNOTATION":
            root_id = cursor
            break
        target = element.get("ANNOTATION_REF")
        if target not in nodes:
            if target is not None:
                chain.append(target)
            issues.append("parent_missing")
            break
        if tiers[tier].get("PARENT_REF") != nodes[target][0]:
            issues.append("parent_tier_mismatch")
        cursor = target
    begin_slot = end_slot = begin = end = root_tier = None
    timing = "unresolved"
    if root_id is not None:
        root_tier, element = nodes[root_id]
        begin_slot, end_slot = element.get("TIME_SLOT_REF1"), element.get("TIME_SLOT_REF2")
        begin = slot_value(begin_slot, slots, "begin", issues)
        end = slot_value(end_slot, slots, "end", issues)
        if begin is not None and end is not None:
            if end < begin:
                issues.append("reversed_interval")
            else:
                timing = "direct" if root_id == aid else "inherited"
    return {"chain": chain, "root_id": root_id, "root_tier": root_tier,
            "begin_slot": begin_slot, "end_slot": end_slot, "begin": begin, "end": end,
            "timing": timing, "issues": list(dict.fromkeys(issues))}


def export_rows(path, wanted=(), sort="source"):
    tiers, nodes, slots, unit = read_eaf(path)
    missing = set(wanted) - tiers.keys()
    if missing:
        raise ValueError(f"unknown tier(s): {sorted(missing)}")
    order = sibling_orders(nodes)
    rows = []
    for position, (aid, (tier, element)) in enumerate(nodes.items(), start=1):
        if wanted and tier not in wanted:
            continue
        rank, size, order_issues = order.get(aid, (None, None, []))
        data = trace(aid, tiers, nodes, slots)
        data["issues"].extend(order_issues)
        rows.append(dict(source=path.name, source_row=position, tier=tier,
                         participant=tiers[tier].get("PARTICIPANT"), id=aid,
                         value=element.findtext("ANNOTATION_VALUE"),
                         kind=element.tag, parent_id=element.get("ANNOTATION_REF"),
                         previous_id=element.get("PREVIOUS_ANNOTATION"),
                         sibling_rank=rank, group_size=size, unit=unit, **data))
    if sort == "time":
        # Stable ties within different groups retain their first source positions.
        first = {}
        def key(row):
            group = (row["tier"], row["parent_id"] or row["id"])
            group_position = first.setdefault(group, row["source_row"])
            return (row["timing"] == "unresolved", row["begin"] is None,
                    row["begin"] or 0, row["end"] is None, row["end"] or 0,
                    group_position, row["sibling_rank"] or row["source_row"])
        rows.sort(key=key)
    return rows


def write_rows(stream, rows, fmt):
    if fmt == "quality":
        by_tier = {}
        for row in rows:
            tier = by_tier.setdefault(row["tier"], {"rows":0, "affected":0, "issues":{}})
            tier["rows"] += 1
            tier["affected"] += bool(row["issues"])
            for issue in row["issues"]:
                summary = tier["issues"].setdefault(issue, {"rows":0, "first":None})
                summary["rows"] += 1
                if summary["first"] is None:
                    summary["first"] = {key:row[key] for key in ("source_row","id","begin_slot","end_slot","chain")}
        json.dump({"rows":len(rows),"affected":sum(bool(r["issues"]) for r in rows),
                   "tiers":by_tier}, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
        return
    if fmt == "json":
        json.dump(rows, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
        return
    writer = csv.DictWriter(stream, fieldnames=FIELDS, dialect="excel-tab",
                            lineterminator="\r\n")
    writer.writeheader()
    for row in rows:
        values = dict(row)
        for key in ("chain", "issues"):
            values[key] = json.dumps(row[key], ensure_ascii=False, separators=(",", ":"))
        writer.writerow(values)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("eaf", type=Path, help="source EAF file")
    parser.add_argument("--format", choices=("tsv", "json", "quality"), default="tsv")
    parser.add_argument("--tier", action="append", default=[], help="exact tier name (repeatable)")
    parser.add_argument("--sort", choices=("source", "time"), default="source")
    parser.add_argument("-o", "--output", type=Path, help="atomically replace this output file")
    parser.add_argument("--strict", action="store_true", help="return 1 after exporting rows with issues")
    args = parser.parse_args(argv)
    try:
        rows = export_rows(args.eaf, args.tier, args.sort)
        if args.output:
            if args.output.exists() and args.eaf.samefile(args.output):
                raise ValueError("output refers to the input EAF")
            temp = None
            try:
                with tempfile.NamedTemporaryFile(dir=args.output.parent, mode="w",
                                                 encoding="utf-8", newline="", delete=False) as file:
                    temp = Path(file.name)
                    write_rows(file, rows, args.format)
                os.replace(temp, args.output)
            finally:
                if temp:
                    temp.unlink(missing_ok=True)
        else:
            write_rows(sys.stdout, rows, args.format)
        affected = sum(bool(row["issues"]) for row in rows)
        print(f"rows={len(rows)} rows_with_issues={affected}", file=sys.stderr)
        return int(args.strict and affected > 0)
    except (OSError, ValueError, ET.ParseError, LookupError) as exc:
        print(f"tier-relay: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
