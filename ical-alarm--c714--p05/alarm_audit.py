#!/usr/bin/env python3
"""Compare exported iCalendar alarm schedules."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from alarm_time import AuditError
from ics_input import read_export, zone


def records(counter):
    return [{"utc": time, "action": action, "count": n}
            for (time, action), n in sorted(counter.items())]


def audit(before_path, after_path, before_zone=None, after_zone=None):
    before, ex_before = read_export(before_path, zone(before_zone) if before_zone else None)
    after, ex_after = read_export(after_path, zone(after_zone) if after_zone else None)
    exclusions = []
    for uid in sorted(ex_before.keys() | ex_after.keys()):
        exclusions.append({"uid": uid, "before": ex_before.get(uid), "after": ex_after.get(uid)})
    totals = dict(events_compared=0, events_changed=0, events_excluded=len(exclusions),
                  kept=0, lost=0, added=0)
    events = []
    for uid in sorted((before.keys() | after.keys()) - (ex_before.keys() | ex_after.keys())):
        old, new = before.get(uid), after.get(uid)
        left = Counter(old["firings"] if old else [])
        right = Counter(new["firings"] if new else [])
        counts = {"kept": left & right, "lost": left - right, "added": right - left}
        if old is None:
            state = "event-added"
        elif new is None:
            state = "event-removed"
        elif (counts["lost"] or counts["added"] or
              any(old[k] != new[k] for k in ("start_utc", "explicit_end_utc", "status"))):
            state = "changed"
        else:
            state = "same-schedule"
        ev = {"uid": uid, "state": state,
              "before": {k: v for k, v in old.items() if k != "firings"} if old else None,
              "after": {k: v for k, v in new.items() if k != "firings"} if new else None}
        for key, counter in counts.items():
            ev[key] = records(counter)
            totals[key] += sum(counter.values())
        totals["events_changed"] += state != "same-schedule"
        totals["events_compared"] += 1
        events.append(ev)
    return {"schema": 1, "floating_zones": {"before": before_zone, "after": after_zone},
            "totals": totals, "events": events, "exclusions": exclusions}


def printable(value):
    return "".join(c if c.isprintable() else repr(c)[1:-1] for c in value)


def report_text(report):
    t = report["totals"]
    lines = [f"Events: {t['events_compared']} compared, {t['events_changed']} changed, "
             f"{t['events_excluded']} excluded",
             f"Alarm firings (UTC): {t['kept']} kept, {t['lost']} lost, {t['added']} added"]
    for ev in report["events"]:
        meta = ev["after"] or ev["before"]
        lines.append(f"\n{ev['state']}  {printable(ev['uid'])}  {printable(meta['summary'])}")
        for side in ("before", "after"):
            info = ev[side]
            if info:
                lines.append(f"  {side}: {info['start_utc']}  end: {info['explicit_end_utc'] or 'unspecified'}"
                             f"  status: {info['status'] or 'unspecified'}")
        for key in ("lost", "added", "kept"):
            for row in ev[key]:
                lines.append(f"  {key:5}  {row['utc']}  {printable(row['action'])}  ×{row['count']}")
    for ex in report["exclusions"]:
        lines.append(f"\nexcluded  {printable(ex['uid'])}")
        for side in ("before", "after"):
            if ex[side]:
                lines.append(f"  {side}: {printable(ex[side])}")
    return "\n".join(lines) + "\n"


def write_output(path, report, inputs):
    if path.exists() and any(os.path.samefile(path, source) for source in inputs):
        raise AuditError("the report destination is an input calendar")
    tmp_name = None
    try:
        with NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as f:
            tmp_name = f.name
            f.write(report)
        os.replace(tmp_name, path)
    finally:
        if tmp_name:
            Path(tmp_name).unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="pre-migration .ics file")
    parser.add_argument("after", type=Path, help="post-migration .ics file")
    parser.add_argument("--before-zone", help="IANA zone for floating/DATE values in before")
    parser.add_argument("--after-zone", help="IANA zone for floating/DATE values in after")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("-o", "--output", type=Path, help="write report atomically (default: stdout)")
    parser.add_argument("--check", action="store_true",
                        help="exit 1 for differences, 3 for incomplete coverage")
    args = parser.parse_args(argv)
    try:
        result = audit(args.before, args.after, args.before_zone, args.after_zone)
        body = (json.dumps(result, indent=2, ensure_ascii=False) + "\n"
                if args.format == "json" else report_text(result))
        if args.output:
            write_output(args.output, body, (args.before, args.after))
        else:
            sys.stdout.write(body)
        if args.check:
            if result["exclusions"]:
                return 3
            return int(bool(result["totals"]["events_changed"]))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"alarm-audit: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
