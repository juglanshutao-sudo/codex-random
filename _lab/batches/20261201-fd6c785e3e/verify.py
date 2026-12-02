"""Check this batch's source identities, evidence files and review relationships."""
import argparse
import hashlib
import json
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def required_files(project, inventory):
    for relative, checksum in inventory.items():
        path = (project / relative).resolve()
        if not path.is_relative_to(project.resolve()):
            raise ValueError(f"evidence outside project: {relative}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"evidence digest changed: {path.relative_to(ROOT)}")


def verify(manifest):
    records = json.loads(manifest.read_text(encoding="utf-8"))
    expected = [f"P{i:02d}" for i in range(1, 17)]
    if [record["slot"] for record in records] != expected:
        raise ValueError("expected slots P01 through P16 in order")
    if len({r["directory"] for r in records}) != 16:
        raise ValueError("duplicate project path")
    totals = dict(review_passed=0, exploratory=0, demand=0)
    for r in records:
        project = ROOT / r["directory"]
        if project.parent != ROOT:
            raise ValueError(f"unexpected directory {project}")
        meta = json.loads((project / "project.json").read_text(encoding="utf-8"))
        if meta["project_id"] != f"{BATCH.name}-{r['slot']}" or meta["batch_id"] != BATCH.name:
            raise ValueError(f"metadata identity does not match {r['slot']}")
        if meta.get("owner") != r["owner"] or meta.get("verified_revision") != r["source_revision"]:
            raise ValueError(f"owner or verified source does not match {r['slot']}")
        required_files(project, r["evidence"])
        if r["status"] == "review_passed":
            if not r["evidence"]:
                raise ValueError(f"missing product evidence for {r['slot']}")
            reviewers = {review["reviewer"] for review in r["reviews"] if review["verdict"] == "pass"}
            if r["owner"] in reviewers or len(reviewers) < (3 if r["exploratory"] else 1):
                raise ValueError(f"invalid review assignments for {r['slot']}")
            for review in r["reviews"]:
                if not (BATCH / review["report"]).is_file():
                    raise ValueError(f"missing review report {review['report']}")
            totals["review_passed"] += 1
            totals["exploratory"] += int(r["exploratory"])
            totals["demand"] += int(r["demand"])
    if totals["review_passed"] != 16 or totals["exploratory"] < 4 or totals["demand"] < 4:
        raise ValueError(f"batch acceptance criteria failed: {totals}")
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", nargs="?", type=Path, default=BATCH / "manifest.json")
    args = parser.parse_args()
    print(json.dumps(verify(args.manifest), ensure_ascii=False))
