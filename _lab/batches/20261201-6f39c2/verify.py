"""Check the projects, evidence and reviewer identities recorded for this batch."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify(row, run_tests):
    slot = row["slot"]
    folder = ROOT / row["project_path"]
    record = read(folder / "project.json")
    assert (record["project_id"], record["batch_id"]) == (row["project_id"], HERE.name)
    assert record["slot"] == slot and record["implementation_commit"] != record["v1_review_commit"]
    assert len(record["references"]) >= 3
    reviewers = set(record["reviewers"])
    assert len(reviewers) >= (3 if record["is_research"] else 1)
    assert record["final_reviewers"] and slot.lower() not in reviewers | set(record["final_reviewers"])
    for name in ["README.md", record["demo"], record["review"], *record["evidence"]]:
        path = (folder / name).resolve()
        assert path.is_relative_to(folder) and path.is_file(), path
    for name in reviewers:
        assert (folder / "reviews" / name / slot / "report.md").is_file()
    assert any(record["implementation_commit"][:10] in f.read_text()
               for f in (folder / "reviews").glob("*/*-final*/report.md"))
    if run_tests:
        if slot == "P10":
            commands = [["node", "test.js"]]
        else:
            directory = "tests" if any((folder/"tests").glob("test*.py")) else "."
            if not list((folder/directory).glob("test*.py")):
                raise ValueError(f"{slot} has no discoverable Python test modules")
            commands = [[sys.executable, "-B", "-m", "unittest", "discover", "-s", directory]]
            if slot == "P09":
                commands += [["node", "test_engine.js"]]
        for command in commands:
            subprocess.run(command, cwd=folder, check=True)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tests", action="store_true", help="also run each selected project's core test suite")
    parser.add_argument("slots", nargs="*", help="optional slot IDs, such as P03 P09")
    args = parser.parse_args()
    rows = read(HERE / "candidates.json")["selected"]
    assert [r["slot"] for r in rows] == [f"P{i:02d}" for i in range(1, 17)]
    assert len({r["project_path"] for r in rows}) == 16
    wanted = set(args.slots) or {r["slot"] for r in rows}
    if not wanted.issubset({r["slot"] for r in rows}):
        parser.error("unknown slot")
    for row in rows:
        if row["slot"] in wanted:
            record = verify(row, args.tests)
            print(f"{row['slot']} {record['implementation_commit'][:10]} {record['name']}", flush=True)


if __name__ == "__main__":
    main()
