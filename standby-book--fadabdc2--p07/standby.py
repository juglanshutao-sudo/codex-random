"""Standby Book — replay a flat rehearsal cue sheet without a playback engine."""
import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

COLUMNS = ("id", "label", "point", "pre_s", "duration_s", "post_s", "next")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")


def millis(value):
    if not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,3})?", value):
        raise ValueError(f"expected seconds such as 0 or 2.375, got {value!r}")
    whole, _, fraction = value.partition(".")
    return int(whole) * 1000 + int(fraction.ljust(3, "0"))


def read_sheet(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if sorted(reader.fieldnames or []) != sorted(COLUMNS):
            raise ValueError(f"{path}: required header {','.join(COLUMNS)}")
        cues = []
        seen = set()
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("wrong number of columns")
                row = {k: v.strip() for k, v in row.items()}
                key = row["id"]
                if not ID.fullmatch(key) or key in seen:
                    raise ValueError(f"invalid or duplicate cue ID {key!r}")
                if not row["label"]:
                    raise ValueError("missing cue label")
                mode = row["next"]
                if mode not in ("manual", "continue", "follow"):
                    raise ValueError(f"unknown next mode {mode!r}")
                post = millis(row["post_s"])
                if post and mode != "continue":
                    raise ValueError("editable post_s requires next=continue")
                cues.append(dict(id=key, label=row["label"], point=row["point"],
                                 pre=millis(row["pre_s"]), duration=millis(row["duration_s"]),
                                 post=post, next=mode))
                seen.add(key)
            except ValueError as exc:
                raise ValueError(f"{path}:{reader.line_num}: {exc}") from exc
    if not cues or cues[-1]["next"] != "manual":
        raise ValueError(f"{path}: end the sheet with a manual row")
    return cues


def overrides(values):
    parsed = {}
    for entry in values:
        key, eq, value = entry.partition("=")
        if not eq or key in parsed or not ID.fullmatch(key):
            raise ValueError(f"invalid or repeated ID=seconds {entry!r}")
        parsed[key] = millis(value)
    return parsed


def read_calls(path, flags):
    """Merge saved observations and one-off GO times without silently replacing a call."""
    times = overrides(flags)
    if path is None:
        return times
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        records = csv.DictReader(stream, strict=True)
        if sorted(records.fieldnames or []) != ["go_s", "id"]:
            raise ValueError(f"{path}: expected header id,go_s")
        for record in records:
            key = (record.get("id") or "").strip()
            if None in record or not ID.fullmatch(key):
                raise ValueError(f"{path}:{records.line_num}: invalid call record")
            if key in times:
                raise ValueError(f"{path}:{records.line_num}: duplicate GO for {key}")
            try:
                times[key] = millis((record["go_s"] or "").strip())
            except ValueError as error:
                raise ValueError(f"{path}:{records.line_num}: {error}") from error
    return times


def call_windows(heads, gos):
    """Absolute time bounds for omitted GOs, from monotone manual calls only."""
    following = None
    windows = {}
    for key in reversed(heads):
        if key in gos:
            following = key
        else:
            windows[key] = dict(through_go=following, latest_ms=gos.get(following))
    previous = None
    for key in heads:
        if key in gos:
            previous = key
        else:
            windows[key].update(from_go=previous, earliest_ms=gos.get(previous, 0))
    return {key: windows[key] for key in heads if key in windows}


def run(cues, gos, durations):
    ids = {r["id"] for r in cues}
    heads = [r["id"] for i, r in enumerate(cues) if i == 0 or cues[i-1]["next"] == "manual"]
    manual = set(heads)
    if extra := gos.keys() - manual:
        raise ValueError(f"GO requires a manual sequence head: {sorted(extra)}")
    if extra := durations.keys() - ids:
        raise ValueError(f"unknown duration override: {sorted(extra)}")
    rows = []
    last_known_go = -1
    for cue in cues:
        key = cue["id"]
        if key in manual:
            source = "manual GO"
            clock = None if key in gos else key
            trigger = gos.get(key, 0)
            if clock is None:
                if trigger < last_known_go:
                    raise ValueError(f"GO {key} precedes an earlier recorded manual GO")
                last_known_go = trigger
        else:
            prev = rows[-1]
            mode = prev["next"]
            source = f"{mode} from {prev['id']}"
            clock = prev["relative_to"]
            trigger = prev["end_ms"] if mode == "follow" else prev["trigger_ms"] + prev["post_ms"]
        start = trigger + cue["pre"]
        duration = durations.get(key, cue["duration"])
        rows.append(dict(id=key, label=cue["label"], point=cue["point"], source=source,
                         relative_to=clock, trigger_ms=trigger, start_ms=start, end_ms=start+duration,
                         pre_ms=cue["pre"], duration_ms=duration, post_ms=cue["post"], next=cue["next"]))
    windows = call_windows(heads, gos)
    for row in rows:
        window = windows.get(row["relative_to"])
        for phase in ("trigger", "start", "end"):
            value = row[phase + "_ms"]
            row[f"earliest_{phase}_ms"] = value if window is None else window["earliest_ms"] + value
            upper = 0 if window is None else window["latest_ms"]
            row[f"latest_{phase}_ms"] = None if upper is None else upper + value
    overlaps = []
    for index, a in enumerate(rows):
        for b in rows[index+1:]:
            if a["relative_to"] == b["relative_to"]:
                lo, hi = max(a["start_ms"], b["start_ms"]), min(a["end_ms"], b["end_ms"])
                if lo < hi:
                    overlaps.append(dict(ids=[a["id"], b["id"]], relative_to=a["relative_to"],
                                         from_ms=lo, to_ms=hi))
    return {"cues": rows, "overlaps": overlaps, "unrecorded_go_windows": windows}


def stamp(anchor, value):
    seconds = f"{value//1000}.{value%1000:03}"
    return f"GO({anchor})+{seconds}" if anchor is not None else seconds


def print_run(report, fmt):
    if fmt == "json":
        return json.dumps(report, ensure_ascii=False, indent=2)
    if fmt == "csv":
        output = io.StringIO(newline="")
        writer = csv.DictWriter(output, fieldnames=report["cues"][0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(report["cues"])
        return output.getvalue().rstrip("\n")
    lines = ["CUE  TRIGGER  ACTION INTERVAL [start,end)  •  CALL / SOURCE"]
    for row in report["cues"]:
        t, a, b = (stamp(row["relative_to"], row[f"{phase}_ms"]) for phase in ("trigger","start","end"))
        lines.append(f"{row['id']}  {t}  [{a},{b})  {row['label']}  •  {row['source']}  {row['point']}")
    if report["unrecorded_go_windows"]:
        lines.append("\nUnrecorded GO windows on the show clock (inclusive seconds)")
        for key, w in report["unrecorded_go_windows"].items():
            lo = stamp(None, w["earliest_ms"])
            hi = "open" if w["latest_ms"] is None else stamp(None, w["latest_ms"])
            earlier = w["from_go"] or "show start"
            later = w["through_go"] or "no later call recorded"
            lines.append(f"{key}  {lo} … {hi}  ({earlier} → {later})")
    lines.append("\nConcurrent actions on a shared clock")
    for pair in report["overlaps"]:
        lines.append(f"{' + '.join(pair['ids'])}  [{stamp(pair['relative_to'],pair['from_ms'])},"
                     f"{stamp(pair['relative_to'],pair['to_ms'])})")
    if not report["overlaps"]:
        lines.append("(none confirmed)")
    if any(r["relative_to"] is not None for r in report["cues"]):
        lines.append("GO(id)+s is relative to an unrecorded call. Cross-clock overlaps are unassessed.")
    return "\n".join(lines)


def compare(before, after):
    old = {r["id"]: r for r in before["cues"]}
    new = {r["id"]: r for r in after["cues"]}
    before_heads = [key for key, r in old.items() if r["source"] == "manual GO"]
    after_heads = [key for key, r in new.items() if r["source"] == "manual GO"]
    shared_heads = set(before_heads) & set(after_heads)
    before_order = {key: i for i, key in enumerate((h for h in before_heads if h in shared_heads), 1)}
    after_order = {key: i for i, key in enumerate((h for h in after_heads if h in shared_heads), 1)}
    changes = []
    for key in dict.fromkeys([*new, *old]):
        if key not in old or key not in new:
            changes.append(dict(id=key, status="added" if key in new else "removed"))
            continue
        a, b = old[key], new[key]
        diff = {}
        if key in shared_heads and before_order[key] != after_order[key]:
            diff["order_among_shared_manual_GOs"] = dict(before=before_order[key], after=after_order[key])
        for field in ("trigger_ms", "start_ms", "end_ms"):
            was = stamp(a["relative_to"], a[field])
            now = stamp(b["relative_to"], b[field])
            if was != now:
                diff[field] = dict(before=was, after=now)
                if a["relative_to"] == b["relative_to"]:
                    diff[field]["delta_ms"] = b[field] - a[field]
        if a["relative_to"] is not None or b["relative_to"] is not None:
            for phase in ("trigger", "start", "end"):
                for limit in ("earliest", "latest"):
                    field = f"{limit}_{phase}_ms"
                    if a[field] != b[field]:
                        diff[field] = dict(before=a[field], after=b[field])
        for field in ("source","next","pre_ms","post_ms","duration_ms","point","label"):
            if a[field] != b[field]:
                diff[field] = dict(before=a[field], after=b[field])
        if diff:
            changes.append(dict(id=key, status="changed", fields=diff))
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    single = sub.add_parser("run", help="trace a rehearsal and export a calling sheet")
    single.add_argument("sheet")
    single.add_argument("--go", action="append", default=[], metavar="ID=SECONDS")
    single.add_argument("--calls", metavar="CSV", help="recorded manual calls (id,go_s)")
    single.add_argument("--duration", action="append", default=[], metavar="ID=SECONDS")
    single.add_argument("--format", choices=("text","csv","json"), default="text")
    diff = sub.add_parser("compare", help="trace timing and call changes by stable ID")
    diff.add_argument("before")
    diff.add_argument("after")
    for name in ("before-go","after-go","before-duration","after-duration"):
        diff.add_argument("--"+name, action="append", default=[], metavar="ID=SECONDS")
    diff.add_argument("--before-calls", metavar="CSV")
    diff.add_argument("--after-calls", metavar="CSV")
    diff.add_argument("--format", choices=("text","json"), default="text")
    args = parser.parse_args()
    try:
        if args.command == "run":
            print(print_run(run(read_sheet(args.sheet), read_calls(args.calls, args.go), overrides(args.duration)), args.format))
        else:
            changes = compare(run(read_sheet(args.before), read_calls(args.before_calls, args.before_go), overrides(args.before_duration)),
                              run(read_sheet(args.after), read_calls(args.after_calls, args.after_go), overrides(args.after_duration)))
            if args.format == "json":
                print(json.dumps(changes, ensure_ascii=False, indent=2))
            else:
                for item in changes:
                    print(item["id"], item["status"])
                    for k, v in item.get("fields", {}).items():
                        print(f"  {k}: {v['before']} → {v['after']}")
                if not changes:
                    print("No changes.")
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"standby: {exc}\n")


if __name__ == "__main__":
    main()
