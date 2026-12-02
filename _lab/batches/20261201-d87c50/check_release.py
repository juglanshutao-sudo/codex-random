"""Validate the batch catalogue's local links, source versions and closure records."""
import argparse
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name


def check_demand(record):
    reference = record["demand_reference"]
    note = (HERE / reference["batch_note"]).read_text()
    heading = "## " + reference["heading"] + "\n"
    assert heading in note, record["slot"]
    section = note.split(heading, 1)[1].split("\n## ", 1)[0]
    assert reference["source"].startswith("https://") and reference["source"] in section, record["slot"]


def validate(final):
    charters = json.loads((HERE / "charters.json").read_text())
    assert len(charters) == 16 and len({c["owner"] for c in charters}) == 16
    assert {c["slot"] for c in charters} == {f"P{i:02d}" for i in range(1, 17)}
    assert len({c["path"] for c in charters}) == 16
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
        if d["demand_evidence"]:
            check_demand(d)
        commit = d["code_commit"]
        assert subprocess.run(["git", "cat-file", "-e", commit + ":" + c["path"]],
                              cwd=ROOT, check=False).returncode == 0, slot
        if d.get("review"):
            assert (path / d["review"]).is_file(), slot
        if d["status"] == "已完成":
            reviewers = d["independent_reviewers"]
            assert len(set(reviewers)) == len(reviewers) and d["owner"] not in reviewers, slot
            assert len(reviewers) >= (3 if d["exploratory"] else 1), slot
            reviews = HERE / "reviews"
            assert commit in (reviews / (slot + "_closure.md")).read_text(), slot
            log = (reviews / (slot + "_testlog.txt")).read_text()
            assert commit in log.splitlines()[0] and log.rstrip().endswith("exit 0"), slot
            if d["exploratory"]:
                for role in ("literature", "methods", "root"):
                    assert (reviews / f"{slot}_{role}.md").is_file(), slot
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
