"""Check release records against the individual project packages. Optionally run their verifiers."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def project_file(project, relative):
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ValueError(f"Invalid project-relative filename {relative!r}")
    target = (project / relative).resolve()
    if not target.is_file() or not target.is_relative_to(project):
        raise ValueError(f"Missing or external project file {relative!r}")
    return target


def check_entry(entry, expected, run):
    slot = entry["slot"]
    project = (ROOT / expected["path"]).resolve()
    metadata = read_json(project_file(project, "project.json"))
    if metadata["project_id"] != f"{BATCH}-{slot}" or metadata["batch_id"] != BATCH:
        raise ValueError(f"Project identity mismatch in {project}")
    if metadata["core_mechanism"] != metadata["mechanism"]:
        raise ValueError(f"Catalogue and local mechanism disagree in {slot}")
    if entry["status"] != "accepted" or not entry["reviewed_commit"]:
        raise ValueError(f"Missing accepted reviewed version for {slot}")
    reviews = entry["reviews"]
    people = {r["reviewer"] for r in reviews}
    required = 3 if entry["research"] else 1
    if len(people) < required or f"/root/{slot.lower()}" in people:
        raise ValueError(f"Review independence or coverage failure for {slot}")
    for item in reviews:
        project_file(project, item["path"])
    for item in entry["checksums"]:
        path = project_file(project, item["path"])
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError(f"Content changed in {slot}: {item['path']}")
    for key in ("demo", "review"):
        project_file(project, metadata[key])
    if run:
        command = list(entry["verify"])
        if command[0] in ("python3", "python"):
            command[0] = sys.executable
        subprocess.run(command, cwd=project, check=True)
    print(f"{slot} {metadata['name']} — {len(people)} independent reviewers", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="execute the recorded per-project verification")
    parser.add_argument("--slot", action="append", help="restrict validation to a slot, e.g. P03")
    args = parser.parse_args()
    expected = {p["slot"]: p for p in read_json(HERE / "discovery.json")["projects"]}
    entries = read_json(HERE / "release.json")["projects"]
    if len(entries) != 16 or {e["slot"] for e in entries} != set(expected):
        raise ValueError("Release and registration slots differ")
    if sum(x["research"] for x in entries) < 4 or sum(x["demand"] for x in entries) < 4:
        raise ValueError("Evidence quotas incomplete")
    wanted = set(args.slot or expected)
    if wanted - expected.keys():
        parser.error("unknown slot")
    for entry in entries:
        if entry["slot"] in wanted:
            check_entry(entry, expected[entry["slot"]], args.run)


if __name__ == "__main__":
    main()
