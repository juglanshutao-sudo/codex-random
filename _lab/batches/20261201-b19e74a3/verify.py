"""Verify this batch's local metadata, immutable code versions and evidence paths."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

BATCH = Path(__file__).resolve().parent.name
ROOT = Path(__file__).resolve().parents[3]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def local_file(project, relative):
    file = (project / relative).resolve()
    if not file.is_relative_to(project) or not file.is_file() or not file.stat().st_size:
        raise ValueError(f"missing or out-of-project evidence {relative!r}")
    return file


def validate(project, slot):
    src = local_file(project, "project.json")
    entry = json.loads(src.read_text())
    if (entry["batch_id"], entry["project_id"], entry["slot"]) != (BATCH, f"{BATCH}-{slot}", slot):
        raise ValueError("batch, project or slot identity mismatch")
    if entry["project_path"] != project.name or entry["owner"] != "/root/" + slot.lower():
        raise ValueError("project ownership or directory mismatch")
    if entry["category"] not in tuple("ABCDEFG"):
        raise ValueError("unknown category")
    for attr in ("demo", "review", "iterations"):
        local_file(project, entry[attr])
    if not entry["run"] or not entry["core_mechanism"] or not entry["status"]:
        raise ValueError("missing run instructions, mechanism or status")
    details = entry["review_records"]
    ids = {row["reviewer"] for row in details}
    if entry["owner"] in ids or len(ids) < (3 if entry["research"] else 1):
        raise ValueError("reviewer independence or minimum count missing")
    for row in details:
        local_file(project, row["path"])
    for evidence in entry["evidence_files"]:
        local_file(project, evidence)
    if entry["demand_evidence"]:
        local_file(project, entry["demand_evidence"])
    rev = entry["verified_source_commit"]
    if not re.fullmatch(r"[a-f0-9]{40}", rev):
        raise ValueError("missing full Git object name")
    for name, expected in entry["verified_files"].items():
        current = local_file(project, name).read_bytes()
        historical = subprocess.check_output(["git", "show", f"{rev}:{project.name}/{name}"], cwd=ROOT)
        if hashlib.sha256(current).hexdigest() != expected or current != historical:
            raise ValueError(f"reviewed artifact changed: {name}")
    if not entry["verified_files"]:
        raise ValueError("no code version anchors")
    return entry


def main():
    errors, rows = [], []
    for i in range(1, 17):
        slot = f"P{i:02}"
        paths = list(ROOT.glob(f"*--b19e--{slot.lower()}"))
        try:
            if len(paths) != 1:
                raise ValueError(f"expected one project, found {len(paths)}")
            rows.append(validate(paths[0], slot))
        except (KeyError, ValueError, OSError, subprocess.CalledProcessError) as error:
            errors.append(f"{slot}: {error}")
    print(f"verified metadata and evidence for {len(rows)}/16 slots")
    for error in errors:
        print(error, file=sys.stderr)
    if len(rows) == 16:
        research = sum(row["research"] for row in rows)
        demand = sum(bool(row["demand_evidence"]) for row in rows)
        print(f"research {research}, documented demand {demand}")
        if min(research, demand) < 4:
            errors.append("quota shortfall")
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
