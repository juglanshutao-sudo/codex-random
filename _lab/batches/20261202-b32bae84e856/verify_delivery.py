"""Inspect the tracked delivery, registered identities and local evidence paths."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def inspect(strict):
    batch = read_json(HERE / "registration.json")
    reviews_path = HERE / "acceptance.json"
    approvals = read_json(reviews_path) if reviews_path.is_file() else {}
    slots = batch["slots"]
    assert [row["slot"] for row in slots] == [f"P{n:02}" for n in range(1, 17)]
    assert len({row["project_id"] for row in slots}) == len({row["path"] for row in slots}) == 16
    assert [row["sequence"] for row in slots] == list(range(slots[0]["sequence"], slots[0]["sequence"] + 16))
    complete, studies, demands = [], [], []
    for row in slots:
        slot = row["slot"]
        project = ROOT / row["path"]
        meta = project / "project.json"
        if not meta.is_file():
            if strict:
                raise ValueError(f"{slot}: no metadata")
            print(slot, "registered")
            continue
        data = read_json(meta)
        assert data["batch_id"] == batch["batch_id"] and data["project_id"] == row["project_id"], slot
        assert data["category"] == row["category"] and data["slot"] == slot, slot
        assert (project / "README.md").is_file() and data["run"], slot
        demo = project / data["demo"]
        assert demo.is_file() and demo.stat().st_size, slot
        record = approvals.get(slot, {})
        passed = record.get("accepted") is True
        if strict and not passed:
            raise ValueError(f"{slot}: independent acceptance pending")
        if passed:
            agents = record["reviewers"]
            assert len(set(agents)) >= (3 if record["exploration"] else 1), slot
            assert record["owner"] not in agents, slot
            for report in record["reports"]:
                assert (HERE / report).is_file(), report
            assert len(record["reports"]) >= len(set(agents)), slot
            assert (HERE / record["review"]).is_file(), slot
            test_commit = record["tested_commit"]
            subtree = subprocess.check_output(
                ["git", "rev-parse", f"{test_commit}:{row['path']}"], cwd=ROOT, text=True
            ).strip()
            assert subtree == record["tested_tree"], slot
            for report in record["reports"]:
                body = (HERE / report).read_text()
                assert test_commit in body and subtree in body, f"{slot}: final report binding"
            assert data.get("tested_commit") == test_commit, slot
            assert (project / data["review"]).resolve() == (HERE / record["review"]).resolve(), slot
            differences = subprocess.check_output(
                ["git", "diff", "--name-only", "-z", test_commit, "--", row["path"]], cwd=ROOT)
            permitted = {f"{row['path']}/{f}" for f in ("README.md", "project.json")}
            changed = {path.decode() for path in differences.split(b"\0") if path}
            assert changed <= permitted, f"{slot}: implementation changed after review: {changed-permitted}"
            complete.append(slot)
            if record["exploration"]:
                studies.append(slot)
            if record["demand_evidence"]:
                assert (HERE / record["demand_evidence"]).is_file(), slot
                demands.append(slot)
        print(slot, data["version"], "accepted" if passed else "under development",
              data["demo"], hashlib.sha256(demo.read_bytes()).hexdigest()[:16])
    print(f"Accepted {len(complete)}/16. Explorations {len(studies)}. Demand-backed {len(demands)}.")
    if strict and (len(complete) != 16 or len(studies) < 4 or len(demands) < 4):
        raise ValueError("Batch quota incomplete")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="require complete independent acceptance")
    inspect(parser.parse_args().strict)
