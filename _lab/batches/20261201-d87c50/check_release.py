"""Validate the batch catalogue's local links, source versions and closure records."""
import argparse
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name

def validate(final):
    charters = json.loads((HERE / "charters.json").read_text())
    assert len(charters) == 16 and len({c["owner"] for c in charters}) == 16
    released = []
    for c in charters:
        slot = c["slot"]
        path = ROOT / c["path"]
        record = path / "project.json"
        if not record.exists() and not final:
            continue
        d = json.loads(record.read_text())
        assert (d["batch_id"], d["slot"], d["owner"], d["project_id"]) == (
            BATCH, slot, c["owner"], BATCH + "-" + slot), slot
        assert d["category"] == c["category"] and d["run"] and d["core_mechanism"], slot
        assert (path / d["demo"]).is_file() and (path / "README.md").is_file(), slot
        commit = d["code_commit"]
        assert subprocess.run(["git", "cat-file", "-e", commit + ":" + c["path"]],
                              cwd=ROOT, check=False).returncode == 0, slot
        if d.get("review"):
            assert (path / d["review"]).is_file(), slot
        if d["status"] == "已完成":
            reviewers = d["independent_reviewers"]
            assert len(set(reviewers)) == len(reviewers) and d["owner"] not in reviewers, slot
            assert len(reviewers) >= (3 if d["exploratory"] else 1), slot
            assert (HERE / "reviews" / (slot + "_closure.md")).is_file(), slot
            released.append(d)
        elif final:
            raise ValueError(f"{slot} has status {d['status']}")
    if final:
        assert len(released) == 16 and sum(d["exploratory"] for d in released) >= 4
        assert sum(d["demand_evidence"] for d in released) >= 4
    print(f"{len(charters)} unique charters; {len(released)} releases with linked evidence")

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--final", action="store_true")
    validate(cli.parse_args().final)
