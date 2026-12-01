"""Check the immutable remote receipt against locally fetched GitHub refs."""
import json
from pathlib import Path
import subprocess

BATCH_DIR = Path(__file__).resolve().parent
ROOT = BATCH_DIR.parents[2]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def record(revision, path):
    return json.loads(git("show", f"{revision}:{path}"))


def verify():
    receipt = json.loads((BATCH_DIR / "remote-receipt.json").read_text())
    delivery = receipt["delivery_commit"]
    feature = receipt["feature_commit"]
    registry = receipt["coordination_verified_at"]
    batch = receipt["batch"]
    for rev, branch in [(delivery, "main"), (registry, "lab/coordination"), (feature, "lab/" + batch)]:
        git("merge-base", "--is-ancestor", rev, "origin/" + branch)
    git("merge-base", "--is-ancestor", feature, delivery)
    catalog = record(delivery, "_lab/catalog/projects.json")
    assert len(receipt["projects"]) == receipt["completed"] == 16
    assert {p["slot"] for p in receipt["projects"]} == {f"P{i:02d}" for i in range(1, 17)}
    for item in receipt["projects"]:
        slot, path = item["slot"], item["directory"]
        assert git("rev-parse", f"{delivery}:{path}") == item["tree"] == git("rev-parse", f"{feature}:{path}")
        meta = record(delivery, path + "/project.json")
        claim = record(registry, f"registry/{batch}/{slot}.json")
        assert meta["code_commit"] == item["reviewed_source"] and meta["status"] == "已完成"
        assert claim["status"] == item["registry_status"] == "completed"
        assert claim["project_path"] == path and claim["claim_sequence"] == item["claim_sequence"]
        assert meta["demo"] == item["demo"] and meta["review"] == item["review"]
        for name in ("demo", "review"):
            git("cat-file", "-e", f"{delivery}:{path}/{item[name]}")
        changed = git("diff", "--name-only", meta["code_commit"], delivery, "--", path).splitlines()
        assert changed == item["reviewed_source_to_delivery_changes"]
        assert set(changed) <= {f"{path}/{name}" for name in ("README.md", "REVIEW.md", "project.json")}
        matches = [row for row in catalog if row["path"] == path]
        assert len(matches) == 1 and matches[0]["status"] == meta["status"] and matches[0]["version"] == "V3"
    print(f"{batch}: verified 16 complete Git trees, source versions, claims, demos and catalogue entries")


if __name__ == "__main__":
    verify()
