"""Check this release's recorded projects, evidence paths and immutable Git trees."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--git", action="store_true", help="also verify the assessed source in local Git history")
    opts = parser.parse_args()
    records = json.loads((BATCH / "release.json").read_text(encoding="utf-8"))
    catalog = {r["path"]: r for r in json.loads((ROOT / "_lab/catalog/projects.json").read_text())}
    slots = [r["slot"] for r in records]
    assert slots == [f"P{i:02}" for i in range(1, 17)], slots
    for record in records:
        slot = record["slot"]
        project = ROOT / record["path"]
        metadata = project / "project.json"
        meta = json.loads(metadata.read_text())
        assert meta["project_id"] == BATCH.name + "-" + slot
        assert meta["batch_id"] == BATCH.name
        assert meta["verified_revision"] == record["verified_revision"]
        assert catalog[record["path"]]["source_sha256"] == hashlib.sha256(metadata.read_bytes()).hexdigest()
        assert meta["run"] and all((project / meta[key]).exists() for key in ("demo", "review"))
        reviewers = set(record["reviewers"])
        assert len(reviewers) >= (3 if record["research"] else 1)
        assert record["owner"] not in reviewers
        assert all((BATCH / path).is_file() for path in record["acceptance_reports"])
        if opts.git:
            files = git("diff", "--name-only", record["verified_revision"], "HEAD", "--", record["path"]).splitlines()
            assert all(path == record["path"] + "/project.json" for path in files), (slot, files)
        print(slot, meta["title"], meta["verified_revision"][:12], len(reviewers))
    print("16 project identities, catalogue hashes, entries and review records verified")

if __name__ == "__main__":
    main()
