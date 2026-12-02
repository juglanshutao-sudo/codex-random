"""Prepare and reconcile a curator's decision sheet for a Specimen Radius run."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from screen import RECORD_FIELDS, digest, new_directory, report, rows

RUN_FILES = ("summary.json", "records.csv", "review.csv", "matches.csv")
IDENTITY = ("row", "occurrenceID", "gbifID")
CONTEXT = ("catalogNumber", "locality", "status", "reason", "nearest_id", "nearest_m")
EDITABLE = ("disposition", "reviewer", "decision_reason")
SHEET = ("run_sha256", *IDENTITY, *CONTEXT, *EDITABLE)
OUT = ("run_sha256", *RECORD_FIELDS, *EDITABLE)
CLOSED = {"retain", "correction_required"}
ALLOWED = CLOSED | {"defer"}


def binding(run):
    files = {name: digest(run/name) for name in RUN_FILES}
    content = json.dumps(files, sort_keys=True, separators=(",", ":")).encode("ascii")
    return {"schema": 1, "run_sha256": hashlib.sha256(content).hexdigest(), "files_sha256": files}


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sheet_row(record, token):
    return {"run_sha256": token, **{k: record[k] for k in (*IDENTITY, *CONTEXT)},
            **dict.fromkeys(EDITABLE, "")}


def prepare(run, output):
    bound = binding(run)
    count = 0
    with new_directory(output) as stage:
        write_json(stage/"binding.json", bound)
        with (rows(run/"review.csv", RECORD_FIELDS) as (_, queue),
              report(stage/"decisions.csv", SHEET) as writer):
            for record in queue:
                writer.writerow(sheet_row(record, bound["run_sha256"]))
                count += 1
        if binding(run) != bound:
            raise ValueError("screening run changed during preparation")
    return f"{count} rows ready for review"


def collect_decisions(sheet, token):
    decisions = {}
    with rows(sheet/"decisions.csv", SHEET) as (_, edits):
        for row in edits:
            key = row["row"]
            if row["run_sha256"] != token:
                raise ValueError(f"row {key}: stale run_sha256")
            if key in decisions:
                raise ValueError(f"row {key}: duplicate decision")
            disposition, reviewer, reason = (row[n].strip() for n in EDITABLE)
            if disposition:
                if disposition not in ALLOWED:
                    raise ValueError(f"row {key}: unknown disposition {disposition!r}")
                if not reviewer or not reason:
                    raise ValueError(f"row {key}: reviewer and reason are required")
            elif reviewer or reason:
                raise ValueError(f"row {key}: disposition is required with a reviewer or reason")
            row.update(disposition=disposition, reviewer=reviewer, decision_reason=reason)
            decisions[key] = row
    return decisions


def reconcile(run, sheet, output):
    expected = binding(run)
    token = expected["run_sha256"]
    if json.loads((sheet/"binding.json").read_text(encoding="utf-8")) != expected:
        raise ValueError("stale sheet: screening inputs, parameters or results differ")
    initial_sheet_hash = digest(sheet/"decisions.csv")
    edits = collect_decisions(sheet, token)
    counts = Counter()
    with new_directory(output) as stage:
        write_json(stage/"binding.json", expected)
        with (rows(run/"review.csv", RECORD_FIELDS) as (_, queue),
              report(stage/"resolved.csv", OUT) as resolved,
              report(stage/"unresolved.csv", OUT) as pending,
              report(stage/"decisions.csv", SHEET) as carry):
            for record in queue:
                key = record["row"]
                pristine = sheet_row(record, token)
                edit = edits.pop(key, pristine)
                if any(pristine[n] != edit[n] for n in (*IDENTITY, *CONTEXT)):
                    raise ValueError(f"row {key}: identity or screening context changed")
                carry.writerow({k: edit[k] for k in SHEET})
                action = edit["disposition"]
                counts[action or "unreviewed"] += 1
                output_row = {"run_sha256": token, **{k:record[k] for k in RECORD_FIELDS},
                              **{k:edit[k] for k in EDITABLE}}
                (resolved if action in CLOSED else pending).writerow(output_row)
        if edits:
            raise ValueError(f"row {next(iter(edits))}: outside screening review queue")
        if initial_sheet_hash != digest(sheet/"decisions.csv") or binding(run) != expected:
            raise ValueError("source reports or decision sheet changed during reconciliation")
        closed = sum(counts[k] for k in CLOSED)
        total = sum(counts.values())
        write_json(stage/"reconciliation.json", {
            "run_sha256": token, "decisions_sha256": initial_sheet_hash,
            "queue_rows": total, "resolved_rows": closed, "unresolved_rows": total-closed,
            "counts": dict(sorted(counts.items())),
        })
    return f"{closed} resolved, {total-closed} unresolved"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_cmd = commands.add_parser("prepare", help="issue a blank decision sheet")
    apply_cmd = commands.add_parser("apply", help="reconcile decisions against a screened run")
    for cmd in (prepare_cmd, apply_cmd):
        cmd.add_argument("run", type=Path, help="directory produced by screen.py")
        if cmd == apply_cmd:
            cmd.add_argument("sheet", type=Path, help="directory containing binding.json and decisions.csv")
        cmd.add_argument("output", type=Path, help="new directory")
    args = parser.parse_args()
    try:
        message = (prepare(args.run,args.output) if args.command == "prepare"
                   else reconcile(args.run,args.sheet,args.output))
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"review: {exc}\n")
    print(message, "→", args.output)


if __name__ == "__main__":
    main()
