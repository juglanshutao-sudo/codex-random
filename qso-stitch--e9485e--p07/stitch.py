#!/usr/bin/env python3
"""Combine two ASCII ADI logbooks and write field-level evidence into a new directory."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

from adi import LogError, definitions, encode, read

START = {"QSO_DATE", "TIME_ON"}
MAX_EDGES = 200_000


def value(rec, key):
    return rec[key].value.strip().upper() if key in rec else ""


def identity(rec):
    key = tuple(value(rec, k) for k in ("CALL", "BAND", "MODE", "SUBMODE"))
    missing = [k for k in ("CALL", "BAND", "MODE", "QSO_DATE", "TIME_ON") if not value(rec, k)]
    if missing:
        raise ValueError("missing " + ", ".join(missing))
    day, clock = (value(rec, k) for k in ("QSO_DATE", "TIME_ON"))
    if not re.fullmatch(r"[0-9]{8}", day) or not re.fullmatch(r"[0-9]{4}([0-9]{2})?", clock):
        raise ValueError("expected QSO_DATE YYYYMMDD and TIME_ON HHMM or HHMMSS")
    canonical = clock.ljust(6, "0")
    try:
        moment = datetime.strptime(day + canonical, "%Y%m%d%H%M%S")
    except ValueError as error:
        raise ValueError(f"invalid UTC date/time {day} {clock}") from error
    seconds = moment.toordinal()*86400 + moment.hour*3600 + moment.minute*60 + moment.second
    return key, seconds


def compatible(left, right):
    # Contradictory own stations or propagation paths can describe distinct QSOs.
    for k in ("STATION_CALLSIGN", "PROP_MODE", "SAT_NAME"):
        a, b = value(left, k), value(right, k)
        if a and b and a != b:
            return False
    return True


def candidates(records, tolerance):
    by_key = defaultdict(list)
    invalid = {}
    left = []
    for rid, rec in records.items():
        try:
            key, t = identity(rec)
        except ValueError as error:
            invalid[rid] = str(error)
            continue
        if rid.startswith("R"):
            by_key[key].append((t, rid))
        else:
            left.append((rid, key, t))
    for bucket in by_key.values():
        bucket.sort()
    edges = {}
    for lid, key, t in left:
        bucket = by_key.get(key, [])
        lo = bisect_left(bucket, (t-tolerance, ""))
        hi = bisect_right(bucket, (t+tolerance, "\uffff"))
        for other, rid in bucket[lo:hi]:
            if compatible(records[lid], records[rid]):
                if len(edges) >= MAX_EDGES:
                    raise LogError(f"more than {MAX_EDGES} candidate pairs; reduce --seconds or split logs by complete callsign groups")
                edges[(lid, rid)] = other - t
    return edges, invalid


def conflicts(a, b):
    result = {}
    for key, field in a.items():
        other = b.get(key)
        if other and (field.value != other.value or field.type.upper() != other.type.upper()):
            result[key] = {"left": asdict(field), "right": asdict(other)}
    return result


def join(a, b, choices):
    result = a.copy()
    for key, field in b.items():
        if key not in result or key in choices or (key in START and "@START" in choices):
            result[key] = field
        elif not result[key].value and field.value:
            result[key] = field
    return result


def identifier(logs, seconds):
    return {"schema": 1, "left_sha256": logs[0].digest, "right_sha256": logs[1].digest,
            "tolerance_seconds": seconds}


def read_choices(path, signature, edges, isolated, records):
    selected = {}
    if path:
        doc = json.loads(path.read_bytes())
        if not isinstance(doc, dict) or set(doc) != {"inputs", "decisions"} or doc["inputs"] != signature:
            raise LogError("decision file belongs to different inputs, order, tolerance or schema; start with the new template")
        if not isinstance(doc["decisions"], list):
            raise LogError("decisions must be an array")
        for row in doc["decisions"]:
            if not isinstance(row, dict) or set(row) != {"left", "right", "action", "take_right"}:
                raise LogError("each decision needs left, right, action and take_right")
            if not all(isinstance(row[k], str) for k in ("left", "right", "action")):
                raise LogError("decision IDs and action must be strings")
            pair = (row["left"], row["right"])
            if pair not in edges or pair in selected:
                raise LogError(f"unexpected or repeated candidate {pair}")
            action, choices = row["action"], row["take_right"]
            if action not in ("merge", "hold") or not isinstance(choices, list) or not all(isinstance(x, str) for x in choices):
                raise LogError(f"{pair}: use merge or hold and a list of take_right field names")
            diff = conflicts(records[pair[0]], records[pair[1]])
            allowed = set(diff) - START
            if START & diff.keys():
                allowed.add("@START")
            if set(choices) - allowed or (action == "hold" and choices):
                raise LogError(f"{pair}: take_right must name a conflicting field, or @START for the entire UTC timestamp")
            selected[pair] = (action, choices)
    return {p: selected.get(p, ("merge" if p in isolated else "hold", [])) for p in edges}


def save_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def operator_sheet(listing, records, invalid, summary):
    lines = ["QSO STITCH / OPERATOR REVIEW",
             f"{summary['left']} left + {summary['right']} right | {summary['output']} output records",
             "Delta = right minus left in UTC seconds. Hold keeps both source records.",
             "IDs count records from 1 in each original log.", ""]
    for item in listing:
        lid, rid = item["left"], item["right"]
        pair = f"{lid} / {rid}"
        state = "isolated" if item["isolated"] else "ambiguous"
        lines.append(f"{pair}  {item['call']}  {item['band']}  {item['mode']} {item['submode']}  "
                     f"{item['delta_seconds_right_minus_left']:+d}s  {state} -> {item['action']}")
        for source in (lid, rid):
            details = " ".join(f"{f.name}={json.dumps(f.value)}" for f in records[source].values())
            lines.append(f"  {source}: {details}")
        if item["conflicts"]:
            lines.append("  Conflicting fields: " + ", ".join(item["conflicts"]))
        if item["take_right"]:
            lines.append("  Take right: " + ", ".join(item["take_right"]))
        lines.append("")
    for source, reason in invalid.items():
        lines.append(f"Kept {source} separately: {reason}")
    lines.extend(["", "Edit a copy of decisions.template.json to adjudicate, then use --decisions with a fresh --out."])
    return "\n".join(lines) + "\n"


def reconcile(logs, tolerance, decisions, stage):
    custom = definitions(logs)
    records = {f"{side}{i}": rec for side, log in zip("LR", logs) for i, rec in enumerate(log.records, 1)}
    edges, invalid = candidates(records, tolerance)
    degree = Counter(node for edge in edges for node in edge)
    isolated = {p for p in edges if degree[p[0]] == degree[p[1]] == 1}
    signature = identifier(logs, tolerance)
    actions = read_choices(decisions, signature, edges, isolated, records)
    pairs, occupied = {}, set()
    template, listing = [], []
    for (lid, rid), delta in edges.items():
        pair = (lid, rid)
        is_isolated = pair in isolated
        action, chosen = actions[pair]
        if action == "merge":
            if lid in occupied or rid in occupied:
                raise LogError(f"{lid}/{rid}: a source record can be merged once; mark the other candidate hold")
            pairs[lid] = (rid, chosen)
            occupied.update(pair)
        row = {"left": lid, "right": rid}
        template.append({**row, "action": "merge" if is_isolated else "hold", "take_right": []})
        listing.append({**row, "delta_seconds_right_minus_left": delta, "isolated": is_isolated,
                        "left_start": [value(records[lid], k) for k in ("QSO_DATE", "TIME_ON")],
                        "right_start": [value(records[rid], k) for k in ("QSO_DATE", "TIME_ON")],
                        "call": value(records[lid], "CALL"), "band": value(records[lid], "BAND"),
                        "mode": value(records[lid], "MODE"), "submode": value(records[lid], "SUBMODE"),
                        "conflicts": conflicts(records[lid], records[rid]), "action": action, "take_right": chosen})
    merged, lineage = [], []
    for source, record in records.items():
        if source.startswith("R") and source in occupied:
            continue
        ids = [source]
        if source in pairs:
            partner, picks = pairs[source]
            ids.append(partner)
            record = join(record, records[partner], picks)
            reason = "isolated-pair" if (source, partner) in isolated else "operator-pair"
        elif source in invalid:
            reason = "invalid-key"
        elif degree[source]:
            reason = "held"
        else:
            reason = "no-candidate"
        merged.append(record)
        lineage.append({"output": len(merged), "sources": ids, "reason": reason})
    output = stage / "merged.adi"
    output.write_bytes(encode(merged, custom))
    if read(output).records != merged:
        raise LogError("output read-back mismatch")
    source_info = {side: {"filename": log.path.name, "sha256": log.digest, "records": len(log.records),
                          "header": log.raw_header} for side, log in zip("LR", logs)}
    summary = {"left": len(logs[0].records), "right": len(logs[1].records), "candidates": len(edges),
               "ambiguous_candidates": len(edges)-len(isolated), "merged_pairs": len(pairs),
               "invalid_keys": len(invalid), "output": len(merged)}
    save_json(stage/"audit.json", {"inputs": source_info, "tolerance_seconds": tolerance, "summary": summary,
                                   "invalid_keys": invalid, "candidates": listing, "outputs": lineage})
    save_json(stage/"decisions.template.json", {"inputs": signature, "decisions": template})
    (stage/"review.txt").write_text(operator_sheet(listing, records, invalid, summary), encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path, help="base logbook with preferred nonempty fields")
    parser.add_argument("right", type=Path, help="supplemental logbook")
    parser.add_argument("--out", required=True, type=Path, help="new output directory")
    parser.add_argument("--seconds", type=int, default=60, help="inclusive UTC tolerance in seconds (default 60)")
    parser.add_argument("--decisions", type=Path, help="edited decisions.template.json for these exact inputs")
    args = parser.parse_args()
    if args.seconds < 0:
        parser.error("--seconds must be nonnegative")
    try:
        if os.path.lexists(args.out):
            raise LogError(f"{args.out} already exists; choose a new --out directory")
        logs = [read(args.left), read(args.right)]
        stage = Path(tempfile.mkdtemp(prefix=".qso-stitch-", dir=args.out.parent))
        try:
            summary = reconcile(logs, args.seconds, args.decisions, stage)
            stage.rename(args.out)
        finally:
            if stage.exists():
                shutil.rmtree(stage)
    except (LogError, OSError, UnicodeError, json.JSONDecodeError) as error:
        parser.exit(2, f"qso-stitch: {error}\n")
    print(f"{summary['left']} left + {summary['right']} right; {summary['merged_pairs']} pairs merged; "
          f"{summary['output']} QSOs written. Ambiguous candidates: {summary['ambiguous_candidates']}. "
          f"Invalid keys: {summary['invalid_keys']}. See {args.out}/audit.json.")


if __name__ == "__main__":
    main()
