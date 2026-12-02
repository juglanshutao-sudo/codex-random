"""Verify this batch's catalogue records, evidence locations and review independence."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

BATCH = "20261202-bcb7c28963"
ROOT = Path(__file__).resolve().parents[3]


def artifact(project: Path, name: str) -> Path:
    target = (project / name).resolve()
    if not target.is_relative_to(project) or not target.is_file():
        raise ValueError(f"{project.name}: missing or external artifact {name!r}")
    return target


def check_project(project: Path, record: dict) -> None:
    slot = record["slot"]
    expected = f"{BATCH}-{slot}"
    if record["project_id"] != expected or record["batch_id"] != BATCH:
        raise ValueError(f"{slot}: project identity mismatch")
    if record["project_path"] != project.name or record["owner"] != "/root/" + slot.lower():
        raise ValueError(f"{slot}: directory or owner mismatch")
    for key in ("title", "category", "core_mechanism", "inputs_outputs", "run", "status"):
        if not record.get(key):
            raise ValueError(f"{slot}: empty {key}")
    artifact(project, "README.md")
    if record.get("status") != "已完成":
        return
    for key in ("demo", "review"):
        artifact(project, record[key])
    for evidence in record["evidence"]:
        file = artifact(project, evidence["path"])
        if hashlib.sha256(file.read_bytes()).hexdigest() != evidence["sha256"]:
            raise ValueError(f"{slot}: evidence changed: {file.name}")
    independent = {r["agent"] for r in record["reviewers"]}
    required = 3 if record["exploratory"] else 1
    if len(independent) < required or record["owner"] in independent:
        raise ValueError(f"{slot}: missing independent reviewers")
    for row in record["reviewers"]:
        artifact(project, row["report"])
        if not row["version"]:
            raise ValueError(f"{slot}: review version missing")
    if not record["evidence"]:
        raise ValueError(f"{slot}: evidence list is empty")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true", help="require all delivery quotas")
    args = parser.parse_args()
    records = {}
    for folder in sorted(ROOT.glob("*--bcb7c28963--p*")):
        meta = folder / "project.json"
        if not meta.exists():
            continue
        record = json.loads(meta.read_text(encoding="utf-8"))
        check_project(folder, record)
        if record["slot"] in records:
            raise ValueError("duplicate slot " + record["slot"])
        records[record["slot"]] = record
    accepted = [r for r in records.values() if r["status"] == "已完成"]
    explorations = sum(bool(r["exploratory"]) for r in accepted)
    demand = sum(bool(r["demand_evidence"]) for r in accepted)
    print(f"{len(records)} records, {len(accepted)} accepted, {explorations} research, {demand} demand-backed")
    if args.final:
        expected = {f"P{i:02d}" for i in range(1, 17)}
        if records.keys() != expected or len(accepted) != 16 or explorations < 4 or demand < 4:
            raise SystemExit("Batch delivery criteria are incomplete.")


if __name__ == "__main__":
    main()
