#!/usr/bin/env python3
"""Offline audit for weekly shifts through clock changes. Python 3.11+."""
import argparse
from dataclasses import replace
from pathlib import Path
import sys
import tempfile

from exchange import decode, differences, encode, records, stamp
from roster import InputError, conflicts, expand, read_plan, tz


def duration(delta):
    minutes, seconds = divmod(int(delta.total_seconds()), 60)
    return (f"{minutes}m" if minutes or not seconds else "") + (f"{seconds}s" if seconds else "")


def local_stamp(moment):
    return moment.isoformat(timespec="seconds" if moment.second else "minutes")


def atomic_write(path, content):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w",
                                         encoding="utf-8", newline="") as output:
            temporary = Path(output.name)
            output.write(content)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def audit(plan, rows, view_zone, issues_only):
    zone = tz(view_zone)
    collisions = list(conflicts(rows))
    involved = {row.uid for clash in collisions for row in (clash.a, clash.b)}
    scheduled = sum(row.resolution.start is not None for row in rows)
    print(f"{plan.id} | {plan.begin} through {plan.end} | gap={plan.gap} fold={plan.fold}")
    print(f"{len(rows)} requested | {scheduled} scheduled | {len(rows)-scheduled} skipped"
          f" | {len(collisions)} conflicts")
    print(f"\nINSTANCES · local request → actual start/end in {view_zone}")
    emitted = False
    for row in rows:
        r = row.resolution
        if issues_only and r.state == "normal" and row.uid not in involved:
            continue
        emitted = True
        print(f"  {row.wall:%Y-%m-%d %H:%M}  {row.rule.zone}  [{r.state}]  "
              f"{row.rule.title} ({row.rule.resource})")
        if r.state.startswith("fold"):
            print("    possible UTC: " + " or ".join(map(stamp, r.candidates)))
        if r.start is None:
            print("    no such local time; omitted from export")
            continue
        if r.state == "gap-shift":
            shift = r.adjusted.replace(tzinfo=None) - row.wall
            print(f"    gap +{duration(shift)} → {local_stamp(r.adjusted)}")
        print(f"    {local_stamp(r.start.astimezone(zone))} → "
              f"{local_stamp(row.end.astimezone(zone))}  ({row.rule.minutes}m)")
    if not emitted:
        print("  None.")
    print("\nRESOURCE CONFLICTS · UTC intersections")
    for c in collisions:
        print(f"  {c.a.rule.resource}: {stamp(c.start)} → {stamp(c.end)} "
              f"({duration(c.end - c.start)})\n"
              f"    {c.a.uid} × {c.b.uid}")
    if not collisions:
        print("  None.")


def compare(original, proposed):
    """Align the same requested wall instances and report only policy effects."""
    first, second = expand(original), expand(proposed)
    old_starts = {r.uid: r.resolution.start for r in first}
    new_starts = {r.uid: r.resolution.start for r in second}
    moves = [uid for uid in sorted(old_starts) if old_starts[uid] != new_starts[uid]]

    def intervals(rows):
        return {tuple(sorted((c.a.uid, c.b.uid))): (c.start, c.end) for c in conflicts(rows)}

    before, after = intervals(first), intervals(second)
    changes = [key for key in sorted(before.keys() | after.keys()) if before.get(key) != after.get(key)]
    print(f"gap={original.gap}, fold={original.fold} → gap={proposed.gap}, fold={proposed.fold}")
    print(f"{len(moves)} changed instance{'s' if len(moves) != 1 else ''} · "
          f"{len(changes)} changed conflict{'s' if len(changes) != 1 else ''}")
    for uid in moves:
        old, new = old_starts[uid], new_starts[uid]
        print(f"  {uid}: {stamp(old) if old else 'skipped'} → {stamp(new) if new else 'skipped'}")
    for key in changes:
        print(f"  {' × '.join(key)}")
        for label, data in (("before", before), ("after", after)):
            if key in data:
                start, end = data[key]
                print(f"    {label}: {stamp(start)} → {stamp(end)} ({duration(end-start)})")
            else:
                print(f"    {label}: no overlap")


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    ops = cli.add_subparsers(dest="command", required=True)
    for cmd, helptext in [("audit", "Expand and inspect the rota"),
                          ("compare", "Compare the plan with alternate gap and fold choices"),
                          ("export", "Write resolved instances to .csv or .ics"),
                          ("verify", "Read a Calendar Fold export and compare it with the rota")]:
        op = ops.add_parser(cmd, help=helptext)
        op.add_argument("plan", type=Path, help="UTF-8 JSON weekly plan")
        if cmd == "audit":
            op.add_argument("--view-zone", default="Etc/UTC", help="IANA display zone")
            op.add_argument("--issues-only", action="store_true", help="Only show exceptional or colliding shifts")
        elif cmd in ("export", "verify"):
            op.add_argument("file", type=Path, help="instance .csv or .ics file")
        op.add_argument("--gap", choices=["skip", "shift"], help="override plan's missing-time decision")
        op.add_argument("--fold", choices=["early", "late"], help="override plan's repeated-time decision")
    return cli


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        original = read_plan(args.plan)
        plan = replace(original, gap=args.gap or original.gap, fold=args.fold or original.fold)
        if args.command == "compare":
            compare(original, plan)
            return 0
        rows = expand(plan)
        if args.command == "audit":
            audit(plan, rows, args.view_zone, args.issues_only)
            return 0
        fmt = args.file.suffix.lower().lstrip(".")
        if fmt not in ("csv", "ics"):
            raise InputError("Instance file name must end in .csv or .ics")
        result = records(rows)
        if args.command == "export":
            if args.file.exists() and args.file.samefile(args.plan):
                raise InputError("Output path is the source plan")
            body = encode(result, fmt)
            if differences(result, decode(body, fmt)):
                raise InputError("Internal export readback differs from the plan")
            atomic_write(args.file, body)
            print(f"Wrote {len(result)} instances to {args.file} ({len(rows)-len(result)} skipped)")
            return 0
        actual = decode(args.file.read_text(encoding="utf-8-sig"), fmt)
        issues = differences(result, actual)
        if issues:
            print(f"{len(issues)} differences\n" + "\n".join(issues))
            return 1
        print(f"Verified {len(result)} instances · UID, titles, resource, zone, policy and timestamps match.")
        return 0
    except (ValueError, OSError) as exc:
        print(f"Calendar Fold: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
