"""Check this batch's catalog, evidence references and author-review separation.

Run from a repository checkout. Add --tests to run each project's documented
portable verification in a private copy. Install the project dependencies first.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify():
    receipt = read_json(BATCH / "registration.json")
    projects = receipt["projects"]
    if [p["slot"] for p in projects] != [f"P{i:02}" for i in range(1, 17)]:
        raise ValueError("registration needs exactly P01–P16 in order")
    if [p["claim_sequence"] for p in projects] != list(range(642, 658)):
        raise ValueError("claim order differs from the accepted transaction")
    for field in ("owner", "project_id", "project_path", "claim_event_id"):
        if len({p[field] for p in projects}) != len(projects):
            raise ValueError(f"duplicate {field} in registration")

    manifests = []
    for project in projects:
        directory = ROOT / project["project_path"]
        data = read_json(directory / "project.json")
        for field in ("project_id", "owner", "slot"):
            if data[field] != project[field]:
                raise ValueError(f"{directory.name}: inconsistent {field}")
        reviewers = set(data["reviewers"])
        required = 3 if data["exploratory"] else 1
        if len(reviewers) < required or project["owner"] in reviewers:
            raise ValueError(f"{directory.name}: check reviewer independence")
        for field in ("demo", "review", "reference_comparison", "demand_evidence"):
            if data.get(field) and not (directory / data[field]).is_file():
                raise ValueError(f"{directory.name}: missing {field}")
        reports = [p for p in (directory / data["review"]).parent.glob("*.md")
                   if p.name != "README.md"]
        if len(reports) < required:
            raise ValueError(f"{directory.name}: missing independent reports")
        if not data.get("verification_commands"):
            raise ValueError(f"{directory.name}: missing runnable checks")
        manifests.append((directory, data))
    if sum(m["exploratory"] for _, m in manifests) < 4:
        raise ValueError("research portfolio incomplete")
    if sum(bool(m["demand_evidence"]) for _, m in manifests) < 4:
        raise ValueError("insufficient projects with demand documentation")
    return manifests


def run_tests(manifests):
    for directory, manifest in manifests:
        with tempfile.TemporaryDirectory(prefix="lab-verify-") as tmp:
            work = Path(tmp) / directory.name
            shutil.copytree(directory, work)
            for command in manifest["verification_commands"]:
                argv = [sys.executable if word == "{python}" else word for word in command]
                print(manifest["slot"], *argv, flush=True)
                subprocess.run(argv, cwd=work, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tests", action="store_true")
    args = parser.parse_args()
    manifests = verify()
    if args.tests:
        run_tests(manifests)
    print(f"Verified {len(manifests)} project manifests and their evidence paths.")
