"""Verify local release receipts against the registered scope and Git objects.

Run at any working directory with Python 3 and a checkout containing the commits.
"""
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def validate(records, receipts, runs):
    by_slot = {r["slot"]: r for r in records}
    slots = {f"P{i:02}" for i in range(1, 17)}
    if set(by_slot) != slots or len(records) != 16:
        raise ValueError("expected one registration per slot P01–P16")
    for key in ("owner", "project_path", "project_id", "claim_sequence"):
        if len({r[key] for r in records}) != 16:
            raise ValueError(f"duplicate registration field {key}")
    if set(receipts) != slots or set(runs) != slots:
        raise ValueError("expected one release receipt and one test record per slot")
    counts = {"verified": 0, "exploratory": 0, "demand": 0}
    for slot, row in sorted(receipts.items()):
        claim = by_slot[slot]
        directory = ROOT / claim["project_path"]
        meta = json.loads((directory / "project.json").read_text())
        if meta["project_id"] != claim["project_id"] or meta["category"] != claim["category"]:
            raise ValueError(f"{slot}: identity or category mismatch")
        if meta["version"] != "V3" or meta["status"] != "已通过独立复验":
            raise ValueError(f"{slot}: unexpected release status")
        run = runs[slot]
        if run["project"] != claim["project_path"] or not run["passed"] or not run["commands"]:
            raise ValueError(f"{slot}: absent or failed integration tests")
        if any(not c["command"] or c["exit"] != 0 for c in run["commands"]):
            raise ValueError(f"{slot}: failed integration command")
        reviewers = row["reviewers"]
        minimum = 3 if row["exploratory"] else 1
        if len(reviewers) < minimum or claim["owner"] in reviewers:
            raise ValueError(f"{slot}: insufficient independent reviewers")
        for reviewer, relative in reviewers.items():
            path = (HERE / relative).resolve()
            if not path.is_relative_to(HERE) or reviewer not in path.read_text():
                raise ValueError(f"{slot}: could not verify review by {reviewer}")
        for relative in row["evidence"]:
            path = (directory / relative).resolve()
            if not path.is_relative_to(directory) or not path.is_file():
                raise ValueError(f"{slot}: missing evidence {relative}")
        for relative, digest in row["code_sha256"].items():
            path = (directory / relative).resolve()
            if not path.is_relative_to(directory) or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"{slot}: evidence no longer matches {relative}")
            for commit in {row["code_commit"], run["checkout"]}:
                blob = git("show", f"{commit}:{path.relative_to(ROOT)}")
                if hashlib.sha256(blob).hexdigest() != digest:
                    raise ValueError(f"{slot}: incorrect Git receipt for {relative} at {commit}")
        if not row["evidence"] or not row["code_sha256"]:
            raise ValueError(f"{slot}: empty evidence")
        counts["verified"] += 1
        counts["exploratory"] += int(row["exploratory"])
        counts["demand"] += int(row["demand"])
    if counts["exploratory"] < 4 or counts["demand"] < 4:
        raise ValueError("batch quotas unmet")
    return counts


if __name__ == "__main__":
    claims = json.loads((HERE / "claims.json").read_text())
    receipts = json.loads((HERE / "receipts.json").read_text())
    runs = json.loads((HERE / "validation.json").read_text())
    print(json.dumps(validate(claims, receipts, runs), indent=2))
