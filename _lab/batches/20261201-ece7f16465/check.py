"""Audit this batch's delivery receipt in a clone with the reviewed commits."""
import json
import subprocess
import sys
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def check(receipt):
    slots = receipt["projects"]
    assert set(slots) == {f"P{n:02}" for n in range(1, 17)}, "must account for all 16 slots"
    qualified = []
    for slot, entry in sorted(slots.items()):
        project = ROOT / entry["path"]
        assert project.resolve().is_relative_to(ROOT) and project.parent == ROOT
        if entry["state"] != "verified":
            print(slot, entry["state"])
            continue
        meta = json.loads((project / "project.json").read_text())
        assert meta["project_id"] == BATCH.name + "-" + slot, slot
        assert (project / "README.md").is_file(), slot
        for item in entry["evidence"]:
            assert (project / item).is_file(), (slot, item)
        assert entry["evidence"], slot
        reviewers = {r["agent"] for r in entry["reviews"]}
        assert entry["owner"] not in reviewers
        assert len(reviewers) >= (3 if entry["research"] else 1), slot
        for review in entry["reviews"]:
            report = BATCH / review["file"]
            assert report.resolve().is_relative_to(BATCH)
            assert report.is_file() and review["agent"] in report.read_text(), (slot, review)
            git("cat-file", "-e", review["revision"] + "^{commit}")
        reviewed = entry["verified_version"]
        assert git("ls-tree", reviewed, "--", entry["path"]), (slot, reviewed)
        changed = git("diff", "--name-only", reviewed, "HEAD", "--", entry["path"])
        bookkeeping = {str(project.relative_to(ROOT) / f) for f in entry.get("later_documentation", [])}
        assert set(changed.splitlines()) <= bookkeeping, (slot, "changes since verification", changed)
        qualified.append(entry)
    research = sum(p["research"] for p in qualified)
    need = sum(p["demand"] for p in qualified)
    print(f"{len(qualified)}/16 locally verifiable projects; {research} research; {need} demand")
    if "--complete" in sys.argv:
        assert len(qualified) == 16 and research >= 4 and need >= 4


if __name__ == "__main__":
    check(json.loads((BATCH / "receipt.json").read_text()))
