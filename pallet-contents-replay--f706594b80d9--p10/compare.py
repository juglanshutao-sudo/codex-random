#!/usr/bin/env python3
"""Compare the serialized contents of one pallet across two inclusive EPCIS event-time cutoffs."""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict

from replay import Invalid, collect, instance, instant, replay_groups, snapshot


def endpoint(view, cutoff):
    return dict(cutoff=cutoff, status=view["status"], leaf_count=None if view["status"] == "blocked"
                else len(view["manifest"]), diagnostics=view["diagnostics"])


def by_serial(view):
    return {row["serial"]: row for row in view["manifest"]}


def edge_index(records):
    """Only actually changed instance edges can substantiate a path break or attachment."""
    mutations = defaultdict(list)
    parent_events = defaultdict(list)
    for row in records:
        if row.get("parent"):
            parent_events[row["parent"]].append(row["event"])
        for child in row.get("changed", []):
            mutations[row["parent"], child].append(dict(parent=row["parent"], child=child,
                                                        effect=row["effect"], event=row["event"]))
    return mutations, parent_events


def transition(serial, before, after, when, indexes):
    mutations, parent_events = indexes
    changed_edges = []
    paths = set()
    for item in (before, after):
        if item:
            paths.update(zip(item["path"], item["path"][1:]))
    for pair in sorted(paths):
        changed_edges.extend(mutations.get(pair, []))
    role_events = []
    if before and not after:
        if any(edge["effect"] in {"removed", "cleared"} for edge in changed_edges):
            basis = "previous_path_edge_removed"
        else:
            # A serialized case can become a known parent while staying packed.
            basis = "leaf_role_changed" if serial in parent_events else "no_path_removal_evidence"
        role_events = parent_events.get(serial, [])
        change = "left_manifest"
    elif after and not before:
        change = "entered_manifest"
        basis = "new_path_edge_added" if any(edge["effect"] == "added" for edge in changed_edges) else "new_leaf_projection"
    else:
        change = "path_changed" if before["path"] != after["path"] else "packing_source_changed"
        basis = "endpoint_paths"
    return dict(time=when, change=change, basis=basis, before=before, after=after,
                changed_edges=changed_edges, parent_events=role_events)


def classify(before, after, steps):
    if before is None:
        return "end_only" if after else "interval_only"
    if after is None:
        return "start_only"
    if before["path"] != after["path"]:
        return "path_changed"
    if any(step["change"] == "left_manifest" for step in steps):
        return "left_and_returned"
    if steps:
        return "same_path_changed_during_interval"
    return "unchanged"


def compare(paths, root, start, end):
    root, start, end = instance(root), instant(start), instant(end)
    if start > end:
        raise Invalid("--from must be at or before --to")
    events, coverage = collect(paths, end)
    anchor = max((event["time"] for event in events if event["time"] <= start), default=None)
    histories = defaultdict(list)
    first_block = None
    observed_issues = {}
    # Each document is read once. Work from the same immutable event set for both
    # cutoffs, and never choose a processing order within a tied instant.
    previous = None
    for when, state in replay_groups(events):
        if when != anchor and (when is None or when <= start):
            continue
        view = snapshot(state, root)
        current = by_serial(view)
        check_time = start if when == anchor else when
        for issue in view["diagnostics"]:
            issue_key = json.dumps(issue, sort_keys=True)
            observed_issues.setdefault(issue_key, dict(first_seen=check_time, issue=issue))
        if view["status"] == "blocked" and first_block is None:
            first_block = dict(time=check_time, diagnostics=view["diagnostics"])
        if when == anchor:
            first = endpoint(view, start)
            initial = current
        elif first_block is None:
            indexes = edge_index(state.journal[cursor:])
            for serial in sorted(previous.keys() | current.keys()):
                old, new = previous.get(serial), current.get(serial)
                if old != new:
                    histories[serial].append(transition(serial, old, new, when, indexes))
        cursor = len(state.journal)
        previous = current
    last = endpoint(view, end)
    report = dict(root=root, start=first, end=last, coverage=coverage, first_block=first_block,
                  status="blocked" if first_block else ("qualified" if observed_issues else "replayed"),
                  interval_diagnostics=list(observed_issues.values()),
                  counts={}, items=[], evidence={})
    referenced = set()
    for entry in observed_issues.values():
        issue = entry["issue"]
        if issue.get("event"):
            referenced.add(issue["event"])
        referenced.update(issue.get("events", []))
    if first_block:
        report["evidence"] = {row["event"]: row for row in state.journal if row["event"] in referenced}
        return report
    for serial in sorted(initial.keys() | current.keys() | histories.keys()):
        before, after = initial.get(serial), current.get(serial)
        steps = histories.get(serial, [])
        kind = classify(before, after, steps)
        report["items"].append(dict(serial=serial, kind=kind, before=before, after=after, transitions=steps))
        for leaf in (before, after):
            if leaf:
                referenced.update(leaf["packing_events"])
        for step in steps:
            referenced.update(change["event"] for change in step["changed_edges"])
            referenced.update(step["parent_events"])
            for leaf in (step["before"], step["after"]):
                if leaf:
                    referenced.update(leaf["packing_events"])
    report["counts"] = dict(sorted(Counter(item["kind"] for item in report["items"]).items()))
    report["evidence"] = {row["event"]: row for row in state.journal if row["event"] in referenced}
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("documents", nargs="+", help="local EPCISDocument files")
    p.add_argument("--pallet", required=True)
    p.add_argument("--from", dest="start", required=True, help="inclusive baseline cutoff")
    p.add_argument("--to", dest="end", required=True, help="inclusive final cutoff")
    p.add_argument("--format", choices=["json", "csv"], default="json")
    args = p.parse_args()
    try:
        report = compare(args.documents, args.pallet, args.start, args.end)
    except (ValueError, OSError, OverflowError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"{report['status']} {report['counts']}", file=sys.stderr)
        for issue in report["interval_diagnostics"]:
            print(json.dumps(issue, ensure_ascii=False), file=sys.stderr)
        if report["first_block"]:
            print("first block", json.dumps(report["first_block"], ensure_ascii=False), file=sys.stderr)
        else:
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(["serial", "kind", "before_json", "after_json", "transitions_json"])
            for row in report["items"]:
                writer.writerow([row["serial"], row["kind"]] + [
                    json.dumps(row[k], ensure_ascii=False) for k in ("before", "after", "transitions")])
    return 3 if report["status"] == "blocked" else 0


if __name__ == "__main__":
    sys.exit(main())
