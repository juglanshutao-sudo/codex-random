"""Verify reviewed version bindings against the delivered Git tree and review files."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

BATCH = "20261201-55f5acddbf"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()


def audit(record):
    slot = record["slot"]
    project = ROOT / record["path"]
    meta = json.loads((project / "project.json").read_text())
    if meta["batch_id"] != BATCH or meta["project_id"] != BATCH + "-" + slot or meta["slot"] != slot:
        raise ValueError(f"{slot} project.json identity differs from release")
    revision = record["code_commit"]
    git("cat-file", "-e", revision + ":" + record["path"])
    # Publication can add cross-links and release metadata after the code review.
    # Every remaining versioned artifact must match the reviewed project tree.
    changed = git("diff", "--name-only", revision, "HEAD", "--", record["path"]).splitlines()
    allowed = {str(project.relative_to(ROOT) / f) for f in ("project.json", "README.md")}
    if set(changed) - allowed:
        raise ValueError(f"{slot} has changes after the recorded code inspection: {sorted(set(changed) - allowed)}")
    reviews = record["independent_reviews"]
    ids = {r["agent"] for r in reviews}
    if len(ids) < (3 if record["exploration"] else 1) or "/root/" + slot.lower() in ids:
        raise ValueError(f"{slot} has an invalid independent-review roster")
    for review in reviews:
        path = (HERE / review["report"]).resolve()
        if not path.is_relative_to(HERE / "reviews") or not path.is_file():
            raise ValueError(f"{slot} missing independent review: {path}")
    for evidence in record["acceptance_evidence"]:
        path = (project / evidence).resolve()
        if not path.is_relative_to(project) or not path.is_file():
            raise ValueError(f"{slot} missing acceptance evidence: {evidence}")
        if evidence not in meta["evidence"] and evidence not in meta.get("screenshots", []):
            raise ValueError(f"{slot} acceptance evidence missing from project metadata: {evidence}")
    for review in reviews:
        report = (HERE / review["report"]).read_text()
        if revision[:7] not in report:
            raise ValueError(f"{slot} final revision missing from {review['report']}")
    if meta["code_commit"] != revision or meta["version"] != record["version"]:
        raise ValueError(f"{slot} recorded release and reviewed code differ")
    if not (project / "README.md").is_file():
        raise ValueError(f"{slot} is missing the run instructions")


def validate_execution(records):
    report = json.loads((HERE / "verification.json").read_text())
    results = {r["slot"]: r for r in report["projects"]}
    if not report["all_16_passed"] or len(results) != len(records):
        raise ValueError("the full project verification record is incomplete")
    if hashlib.sha256((HERE / "run_checks.py").read_bytes()).hexdigest() != report["runner_sha256"]:
        raise ValueError("verification records refer to a different runner")
    for record in records:
        result = results[record["slot"]]
        if not result["checks"] or not all(row["passed"] for row in result["checks"]):
            raise ValueError(f"{record['slot']} includes an unresolved execution failure")
        tree = git("rev-parse", record["code_commit"] + ":" + record["path"])
        if tree != result["tree"]:
            raise ValueError(f"{record['slot']} executed a different project tree")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=HERE / "releases.json")
    args = parser.parse_args()
    records = json.loads(args.manifest.read_text())["projects"]
    slots = {r["slot"] for r in records}
    if len(records) != 16 or slots != {f"P{i:02}" for i in range(1, 17)}:
        raise ValueError("release must cover 16 distinct slots")
    if sum(r["exploration"] for r in records) < 4 or sum(r["demand_supported"] for r in records) < 4:
        raise ValueError("release misses an evidence quota")
    validate_execution(records)
    for record in records:
        audit(record)
    print(f"{len(records)} project identities, review rosters, code versions, and evidence paths verified")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
