"""Check the published Atlas catalogue, its receipts, and locally resolvable evidence."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def load(file):
    return json.loads(file.read_text(encoding="utf-8"))


def check():
    charter = load(BATCH / "charter.json")
    catalog = {entry["path"]: entry for entry in load(ROOT / "_lab/catalog/projects.json")}
    slots, ids = set(), set()
    research = demand = 0
    checks = {row["slot"]: row for row in load(BATCH / "checks.json")}
    for claim in charter["primary"]:
        slot, path = claim["slot"], claim["project_path"]
        assert slot not in slots and claim["project_id"] not in ids, f"Duplicate identity: {slot}"
        slots.add(slot)
        ids.add(claim["project_id"])
        folder = ROOT / path
        meta = load(folder / "project.json")
        assert meta["project_id"] == claim["project_id"] and meta["slot"] == slot, path
        assert catalog[path]["project_id"] == meta["project_id"], f"Index missing {path}"
        digest = hashlib.sha256((folder / "project.json").read_bytes()).hexdigest()
        assert catalog[path]["source_sha256"] == digest, f"Index has stale metadata for {path}"
        assert checks[slot]["path"] == path and checks[slot]["checks"], slot
        assert all(cmd["exit"] == 0 for cmd in checks[slot]["checks"]), slot
        if meta["demand_evidence"]:
            assert (folder / meta["demand_evidence"]).is_file(), slot
        reports = re.findall(r"\[[^\]]+\]\(([^)]+)\)", (folder / meta["review"]).read_text())
        assert reports and all((folder / report).is_file() for report in reports), slot
        for field in ("review", "demo"):
            assert (folder / meta[field]).is_file(), f"{slot} {field}"
        for rel in meta["evidence"]:
            assert (folder / rel).is_file(), f"{slot} {rel}"
        assert meta["status"] == "完成", f"{slot} {meta['status']}"
        reviewers = set(meta["reviewers"])
        assert meta["owner"] not in reviewers and len(reviewers) >= (3 if meta["research"] else 1), slot
        subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e",
                        meta["verified_commit"] + ":" + path], check=True)
        research += bool(meta["research"])
        demand += bool(meta["demand_evidence"])
    assert len(slots) == 16 and research >= 4 and demand >= 4, (len(slots), research, demand)
    print(f"{len(slots)} project receipts, {research} research, {demand} demand-backed")


if __name__ == "__main__":
    try:
        check()
    except (AssertionError, OSError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Delivery check: {error}")
