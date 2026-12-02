"""Verify the published batch manifest against a checked-out repository tree."""
import csv
import hashlib
import json
import subprocess
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def verify():
    manifest = json.loads((BATCH / "release.json").read_text())
    with (BATCH / "selection.tsv").open() as source:
        selected = list(csv.DictReader(source, delimiter="\t"))
    assert len(selected) == len(manifest) == 16
    assert len({r["path"] for r in manifest}) == 16
    assert len({r["owner"] for r in manifest}) == 16
    totals = {"research": 0, "demand": 0}
    have_git = (ROOT / ".git").exists()
    for i, (record, topic) in enumerate(zip(manifest, selected), start=1):
        slot = f"P{i:02}"
        assert record["slot"] == slot
        assert record["path"] == f"projects/{topic['slug']}--88bb--{slot.lower()}"
        project = ROOT / record["path"]
        metadata = json.loads((project / "project.json").read_text())
        assert metadata["project_id"] == BATCH.name + "-" + slot
        assert metadata["slot"] == slot
        assert metadata["category"] == topic["category"]
        assert record["owner"] == metadata["owner"]
        if have_git:
            tree = subprocess.check_output(["git", "rev-parse", "HEAD:" + record["path"]], cwd=ROOT, text=True).strip()
            assert tree == record["project_tree"], (slot, tree, record["project_tree"])
            source = record["source_commit"]
            # Shallow clones may lack the historical commit while still having the release tree.
            present = subprocess.run(["git", "cat-file", "-e", source + "^{commit}"], cwd=ROOT, capture_output=True)
            if present.returncode == 0:
                original = subprocess.check_output(["git", "rev-parse", source + ":" + record["path"]], cwd=ROOT, text=True).strip()
                assert original == tree, (slot, source, original, tree)
        reviewers = set(record["reviewers"])
        assert record["owner"] not in reviewers
        assert len(reviewers) == len(record["reviewers"])
        assert len(reviewers) >= (3 if record["research"] else 1)
        for key in ("run", "demo", "review"):
            target = (project / metadata[key]).resolve()
            assert target.is_relative_to(project) and target.is_file(), target
        assert hashlib.sha256((project / metadata["review"]).read_bytes()).hexdigest() == record["review_sha256"]
        if record["demand"]:
            assert (project / record["demand_evidence"]).is_file()
        print(slot, metadata["title"], "reviewers:", ", ".join(sorted(reviewers)))
        for key in totals:
            totals[key] += record[key]
    assert min(totals.values()) >= 4
    print("16 unique deliverables;", totals)


if __name__ == "__main__":
    verify()
