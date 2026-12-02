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

from adi import Field, LogError, definitions, encode, read

START = {"QSO_DATE", "TIME_ON"}
END = {"QSO_DATE_OFF", "TIME_OFF"}
TIMING = START | END
MAX_EDGES = 200_000


def value(rec, key):
    return rec[key].value.strip().upper() if key in rec else ""


def utc_seconds(day, clock):
    if not re.fullmatch(r"[0-9]{8}", day) or not re.fullmatch(r"[0-9]{4}([0-9]{2})?", clock):
        raise ValueError(f"invalid UTC date/time {day} {clock}")
    try:
        moment = datetime.strptime(day + clock.ljust(6, "0"), "%Y%m%d%H%M%S")
    except ValueError as error:
        raise ValueError(f"invalid UTC date/time {day} {clock}") from error
    return moment.toordinal()*86400 + moment.hour*3600 + moment.minute*60 + moment.second


def interval(rec):
    day = value(rec, "QSO_DATE")
    start = utc_seconds(day, value(rec, "TIME_ON"))
    end_day = value(rec, "QSO_DATE_OFF")
    off = value(rec, "TIME_OFF")
    if not off:
        if end_day and utc_seconds(end_day, "235959") < start:
            raise ValueError("explicit QSO_DATE_OFF precedes QSO_DATE")
        return start, None
    finish = utc_seconds(end_day or day, off)
    if finish < start:
        if end_day:
            raise ValueError("explicit QSO_DATE_OFF / TIME_OFF precedes the start")
        finish += 86400
        if finish // 86400 > datetime.max.toordinal():
            raise ValueError("inferred TIME_OFF is beyond the supported calendar")
    return start, finish


def identity(rec):
    key = tuple(value(rec, k) for k in ("CALL", "BAND", "MODE", "SUBMODE"))
    missing = [k for k in ("CALL", "BAND", "MODE", "QSO_DATE", "TIME_ON") if not value(rec, k)]
    if missing:
        raise ValueError("missing " + ", ".join(missing))
    return key, interval(rec)[0]


def default_time_source(a, b):
    """Pick a whole span when its start is shared. None requires an operator."""
    left_end, right_end = END & a.keys(), END & b.keys()
    if not (left_end or right_end):
        return "left"
    if interval(a)[0] != interval(b)[0]:
        return None
    if not left_end:
        return "right"
    if not right_end:
        return "left"
    if all(value(a, k) == value(b, k) for k in END):
        return "left"
    return None


def time_window(rec):
    start, finish = interval(rec)

    def iso_utc(seconds):
        day, sec = divmod(seconds, 86400)
        hour, sec = divmod(sec, 3600)
        minute, sec = divmod(sec, 60)
        return f"{datetime.fromordinal(day).date().isoformat()}T{hour:02d}:{minute:02d}:{sec:02d}Z"

    if finish is None:
        basis = "end date only" if value(rec, "QSO_DATE_OFF") else "end unknown"
    elif value(rec, "QSO_DATE_OFF"):
        basis = "explicit end date"
    elif finish // 86400 > start // 86400:
        basis = "inferred next UTC day"
    else:
        basis = "inferred same UTC day"
    return {"start_utc": iso_utc(start), "end_utc": iso_utc(finish) if finish is not None else None,
            "duration_seconds": finish - start if finish is not None else None,
            "end_basis": basis}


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


def join(a, b, choices, time_source):
    result = a.copy()
    # Copy the entire interval from its selected source, including absent fields.
    # Delete discarded end fields even when the chosen side has an unknown end.
    if time_source == "right" or "@START" in choices:
        for key in ("QSO_DATE", "TIME_ON", "QSO_DATE_OFF", "TIME_OFF"):
            if key in b:
                result[key] = b[key]
            else:
                result.pop(key, None)
    for key, field in b.items():
        if key in TIMING:
            continue
        if key not in result or key in choices:
            result[key] = field
        elif not result[key].value and field.value:
            result[key] = field
    return result


def identifier(logs, seconds):
    return {"schema": 1, "left_sha256": logs[0].digest, "right_sha256": logs[1].digest,
            "tolerance_seconds": seconds}


def read_choices(path, signature, edges, automatic, records, time_sources):
    selected = {}
    if path:
        doc = json.loads(path.read_bytes())
        if not isinstance(doc, dict) or set(doc) != {"inputs", "decisions"} or doc["inputs"] != signature:
            raise LogError("decision file belongs to different inputs, order, tolerance or schema; start with the new template")
        if not isinstance(doc["decisions"], list):
            raise LogError("decisions must be an array")
        for row in doc["decisions"]:
            required = {"left", "right", "action", "take_right"}
            if not isinstance(row, dict) or not required <= row.keys() <= required | {"interval_source"}:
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
            timing = time_sources[pair]
            explicit = row.get("interval_source")
            has_end = bool(END & (records[pair[0]].keys() | records[pair[1]].keys()))
            if explicit is not None and (explicit not in ("left", "right") or not has_end or action != "merge"):
                raise LogError(f"{pair}: choose interval_source left or right only when merging dated intervals")
            if timing is None and action == "merge" and not explicit:
                raise LogError(f"{pair}: conflicting time intervals require interval_source left or right")
            allowed = set(diff) - TIMING
            if not has_end and START & diff.keys():
                allowed.add("@START")
            if set(choices) - allowed or (action == "hold" and choices):
                raise LogError(f"{pair}: take_right must name a conflicting field, or @START for the entire UTC timestamp")
            selected[pair] = (action, choices, explicit or timing)
    return {p: selected.get(p, ("merge" if p in automatic else "hold", [], time_sources[p])) for p in edges}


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
            if item.get("time_windows"):
                window = item["time_windows"][source]
                duration = window["duration_seconds"]
                length = f"{duration} s" if duration is not None else "unknown duration"
                lines.append(f"    UTC {window['start_utc']} to {window['end_utc'] or '?'}"
                             f" | {length} | {window['end_basis']}")
        if item.get("interval_review"):
            lines.append("  " + item["interval_review"] + " Set interval_source to left or right for a merge.")
        if item.get("interval_source"):
            lines.append("  Full time interval from: " + item["interval_source"])
        if item["conflicts"]:
            lines.append("  Conflicting fields: " + ", ".join(item["conflicts"]))
        if item["take_right"]:
            lines.append("  Take right: " + ", ".join(item["take_right"]))
        lines.append("")
    for source, reason in invalid.items():
        lines.append(f"Kept {source} separately: {reason}")
    lines.extend(["", "Edit a copy of decisions.template.json to adjudicate, then use --decisions with a fresh --out."])
    return "\n".join(lines) + "\n"


def reconcile(logs, tolerance, decisions, stage, explicit_dates=False):
    custom = definitions(logs)
    records = {f"{side}{i}": rec for side, log in zip("LR", logs) for i, rec in enumerate(log.records, 1)}
    edges, invalid = candidates(records, tolerance)
    degree = Counter(node for edge in edges for node in edge)
    isolated = {p for p in edges if degree[p[0]] == degree[p[1]] == 1}
    signature = identifier(logs, tolerance)
    time_sources = {p: default_time_source(records[p[0]], records[p[1]]) for p in edges}
    automatic = {p for p in isolated if time_sources[p] is not None}
    actions = read_choices(decisions, signature, edges, automatic, records, time_sources)
    pairs, occupied = {}, set()
    template, listing = [], []
    for (lid, rid), delta in edges.items():
        pair = (lid, rid)
        is_isolated = pair in isolated
        action, chosen, timing = actions[pair]
        if action == "merge":
            if lid in occupied or rid in occupied:
                raise LogError(f"{lid}/{rid}: a source record can be merged once; mark the other candidate hold")
            pairs[lid] = (rid, chosen, timing)
            occupied.update(pair)
        row = {"left": lid, "right": rid}
        choice = {**row, "action": "merge" if pair in automatic else "hold", "take_right": []}
        if time_sources[pair] is None:
            choice["interval_source"] = None
            row["interval_review"] = "Select a whole interval from one log; start and end evidence differ."
        if END & (records[lid].keys() | records[rid].keys()):
            row["interval_source"] = timing if action == "merge" else None
            row["time_windows"] = {src: time_window(records[src]) for src in pair}
        template.append(choice)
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
            partner, picks, timing = pairs[source]
            ids.append(partner)
            record = join(record, records[partner], picks, timing)
            reason = "isolated-pair" if (source, partner) in automatic else "operator-pair"
        elif source in invalid:
            reason = "invalid-key"
        elif degree[source]:
            reason = "held"
        else:
            reason = "no-candidate"
        entry = {"output": len(merged)+1, "sources": ids, "reason": reason}
        if explicit_dates and not value(record, "QSO_DATE_OFF") and value(record, "TIME_OFF"):
            try:
                _, finish = interval(record)
            except ValueError:
                finish = None
            if finish is not None:
                inferred = datetime.fromordinal(finish // 86400).date().isoformat().replace("-", "")
                record = {**record, "QSO_DATE_OFF": Field("QSO_DATE_OFF", "", inferred)}
                entry["materialized_end_date"] = inferred
        merged.append(record)
        lineage.append(entry)
    output = stage / "merged.adi"
    output.write_bytes(encode(merged, custom))
    if read(output).records != merged:
        raise LogError("output read-back mismatch")
    source_info = {side: {"filename": log.path.name, "sha256": log.digest, "records": len(log.records),
                          "header": log.raw_header} for side, log in zip("LR", logs)}
    summary = {"left": len(logs[0].records), "right": len(logs[1].records), "candidates": len(edges),
               "ambiguous_candidates": len(edges)-len(isolated), "merged_pairs": len(pairs),
               "invalid_keys": len(invalid), "output": len(merged)}
    held_timing = sum(time_sources[p] is None and actions[p][0] == "hold" for p in edges)
    if held_timing:
        summary["held_interval_candidates"] = held_timing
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
    parser.add_argument("--explicit-end-dates", action="store_true",
                        help="write an inferred QSO_DATE_OFF when TIME_OFF determines a valid end date")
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
            summary = reconcile(logs, args.seconds, args.decisions, stage, args.explicit_end_dates)
            stage.rename(args.out)
        finally:
            if stage.exists():
                shutil.rmtree(stage)
    except (LogError, OSError, UnicodeError, json.JSONDecodeError) as error:
        parser.exit(2, f"qso-stitch: {error}\n")
    if summary.get("held_interval_candidates"):
        print(f"{summary['held_interval_candidates']} candidate interval(s) held for a source choice.")
    print(f"{summary['left']} left + {summary['right']} right; {summary['merged_pairs']} pairs merged; "
          f"{summary['output']} QSOs written. Ambiguous candidates: {summary['ambiguous_candidates']}. "
          f"Invalid keys: {summary['invalid_keys']}. See {args.out}/audit.json.")


if __name__ == "__main__":
    main()
