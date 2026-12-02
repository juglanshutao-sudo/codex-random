"""Validate this batch's published paths, evidence, review assignments and code pins."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name


def ensure(value, message):
    if not value:
        raise ValueError(message)


def project_file(folder, name):
    ensure(isinstance(name, str) and bool(name), f"{folder.name}: empty evidence path")
    path = (folder / name).resolve()
    ensure(path.is_relative_to(folder.resolve()) and path.is_file(), f"Missing or invalid: {path}")
    return path


def verify():
    candidates = json.loads((HERE / "candidates.json").read_text())
    selected = [item for item in candidates if item["slot"]]
    ensure(len(selected) == 16 and len(candidates) >= 22, "candidate count")
    people = set()
    catalogue_file = ROOT / "_lab/catalog/projects.json"
    catalogue = {}
    if catalogue_file.is_file():
        catalogue = {row["path"]: row for row in json.loads(catalogue_file.read_text())}
    bundle_results = json.loads((HERE / "verification/offline-bundles.json").read_text())
    for result in bundle_results:
        archive = ROOT / result["project"] / "offline.zip"
        ensure(hashlib.sha256(archive.read_bytes()).hexdigest() == result["sha256"], str(archive))
    exploratory = demand = tasks = 0
    for i, item in enumerate(selected, 1):
        slot = f"P{i:02}"
        folder = ROOT / f"{item['slug']}--33f78d6c--{slot.lower()}"
        record = json.loads(project_file(folder, "project.json").read_text())
        ensure(record["project_id"] == f"{BATCH}-{slot}" and record["project_path"] == folder.name, slot)
        ensure(record["owner"] not in people, "owner reused: " + slot)
        people.add(record["owner"])
        for key in ("source", "review", "evidence", "demo"):
            project_file(folder, record[key])
        ensure(record["status"] in {"研发通过", "已交付"}, "pending: " + slot)
        ensure(len(set(record["references"])) >= 3, "insufficient reference pointers: " + slot)
        if record.get("demand_evidence"):
            project_file(folder, record["demand_evidence"])
        if record["status"] == "已交付":
            receipt = record.get("remote_receipt", "")
            prefix = "https://github.com/juglanshutao-sudo/codex-random/commit/"
            ensure(receipt.startswith(prefix), "missing source receipt: " + slot)
            revision = receipt[len(prefix):]
            ensure(len(revision) == 40 and all(c in "0123456789abcdef" for c in revision), receipt)
            for key in ("source", "demo", "evidence", "review"):
                path = project_file(folder, record[key])
                at_receipt = subprocess.check_output(["git", "show", f"{revision}:{folder.name}/{record[key]}"], cwd=ROOT)
                ensure(at_receipt == path.read_bytes(), f"Changed since publication: {path}")
        if catalogue:
            entry = catalogue.get(folder.name, {})
            for key in ("project_id", "status", "demo", "review", "run"):
                ensure(entry.get(key) == record[key], f"Catalogue mismatch: {slot}.{key}")
        reviewers = set(record["reviewers"])
        ensure(record["owner"] not in reviewers, "self-review: " + slot)
        ensure(len(reviewers) >= (3 if record["research"] else 1), "missing independent review: " + slot)
        for name, digest in record["code_sha256"].items():
            current = project_file(folder, name)
            ensure(hashlib.sha256(current.read_bytes()).hexdigest() == digest, f"Changed code: {current}")
            repo_path = current.relative_to(ROOT).as_posix()
            published = subprocess.check_output(["git", "show", f"{record['verified_code_commit']}:{repo_path}"], cwd=ROOT)
            ensure(hashlib.sha256(published).hexdigest() == digest, f"Wrong code revision: {current}")
        ensure(record["code_sha256"], "No verified code: " + slot)
        exploratory += bool(record["research"])
        demand += bool(record.get("demand_evidence"))
        tasks += len(reviewers)
        print(f"{slot} {record['name']}: {len(reviewers)} independent reviewer(s), {len(record['code_sha256'])} source digest(s)")
    ensure(exploratory >= 4 and demand >= 4, "batch quotas")
    print(f"Verified 16 project records, {exploratory} research records, {demand} demand records and {tasks} review assignments.")


if __name__ == "__main__":
    try:
        verify()
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
