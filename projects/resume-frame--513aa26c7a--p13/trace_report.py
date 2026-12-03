"""Project verified events into a continuation lifetime at a chosen event boundary."""


def lifetimes(result, at=None, handle_id=None):
    events = result["trace"]
    if at is not None and not 0 <= at <= len(events):
        raise ValueError(f"event boundary must lie between 0 and {len(events)}")
    through = len(events) if at is None else at
    records, unhandled = {}, []
    for index, event in enumerate(events[:through], start=1):
        kind = event["event"]
        if kind == "perform":
            if event["handler"] is None:
                unhandled.append({"event": index, "op": event["op"], "arg": event["arg"], "path": event["path"]})
                continue
            captured = event["captured"]
            # Captures are stored delimiter first. Lookup walked the opposite way.
            skipped = [f for f in reversed(captured[1:]) if f["kind"] == "handler"]
            records[event["handle"]] = {
                "handle": event["handle"], "op": event["op"], "arg": event["arg"],
                "capture": {"event": index, "path": event["path"], "handler": captured[0],
                            "forwarded_through": skipped, "frames": [f["id"] for f in captured]},
                "state": "captured",
            }
        elif kind == "resume":
            row = records[event["handle"]]
            row["resume"] = {"event": index, "path": event["path"], "value": event["value"],
                             "frames": event["restored"]}
            row["state"] = "resumed"
        elif kind == "resume-return":
            row = records[event["handle"]]
            row["return"] = {"event": index, "path": event["path"], "value": event["value"]}
            row["state"] = "returned"
    if handle_id is not None:
        if handle_id not in records:
            raise ValueError(f"k{handle_id} has not been captured by event {through}")
        rows = [records[handle_id]]
    else:
        rows = list(records.values())
    report = {"through": through, "handles": rows, "unhandled": unhandled}
    if at is None:
        report["outcome"] = {"error": result["error"]} if "error" in result else {"value": result["value"]}
        # Only a finished, successful run proves that these control paths were
        # abandoned. A step limit or fault cannot establish that a clause chose to abort.
        if "value" in result:
            for row in rows:
                if row["state"] == "captured":
                    row["state"] = "never-resumed"
                elif row["state"] == "resumed":
                    row["state"] = "exited-without-return"
    return report


def describe(report):
    def location(frame):
        return f"#{frame['id']}@{frame['path'] or '<root>'}"

    lines = [f"through event {report['through']}"]
    for row in report["handles"]:
        capture = row["capture"]
        route = [location(f) for f in capture["forwarded_through"]] + [location(capture["handler"])]
        lines.extend([
            f"k{row['handle']}  {row['op']}({row['arg']})  {row['state']}",
            f"  E{capture['event']} captured at {capture['path'] or '<root>'}",
            f"  handler search {' → '.join(route)} | captured frames {capture['frames']}",
        ])
        for key in ("resume", "return"):
            if key in row:
                point = row[key]
                lines.append(f"  E{point['event']} {key} {point['value']} at {point['path'] or '<root>'}")
    for failure in report["unhandled"]:
        lines.append(f"E{failure['event']} unhandled {failure['op']} at {failure['path'] or '<root>'}")
    if "outcome" in report:
        outcome = report["outcome"]
        if "value" in outcome:
            lines.append(f"program returned {outcome['value']}")
        else:
            issue = outcome["error"]
            lines.append(f"program stopped with {issue['kind']} at {issue['path'] or '<root>'}")
    return "\n".join(lines)
