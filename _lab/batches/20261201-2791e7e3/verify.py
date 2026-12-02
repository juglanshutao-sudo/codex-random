"""Check the 16 published records, review provenance and links; optionally run acceptance commands."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

BATCH = Path(__file__).resolve().parent.name
ROOT = Path(__file__).resolve().parents[3]


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def evidence(project, path):
    item = (project / path).resolve()
    require(item.is_relative_to(project.resolve()) and item.is_file(), f"Missing evidence: {item}")


def verify(project, execute):
    data = json.loads((project / "project.json").read_text())
    slot = data["slot"]
    require(data["project_id"] == BATCH + "-" + slot, f"{slot}: identity")
    require(project.name == data["project_path"], f"{slot}: path")
    require(data["status"] == "已完成", f"{slot}: {data['status']}")
    for key in ("demo", "review", "validation_evidence", "final_recheck"):
        evidence(project, data[key])
    if data["need_driven"]:
        evidence(project, data["need_evidence"])
    if data["exploratory"]:
        evidence(project, data["research_evidence"])
    reviews = data["independent_reviews"]
    people = {review["task"] for review in reviews}
    require(data["owner"] not in people, f"{slot}: author signed independent review")
    require(len(people) >= (3 if data["exploratory"] else 1), f"{slot}: insufficient reviewers")
    for review in reviews:
        evidence(project, review["report"])
    source = data["verified_source_commit"]
    result = subprocess.run(["git", "-C", str(ROOT), "ls-tree", source, "--", project.name],
                            check=True, text=True, capture_output=True)
    require(bool(result.stdout.strip()), f"{slot}: source tree missing at {source}")
    tree = result.stdout.split()[2]
    require(tree == data["verified_source_tree"], f"{slot}: source tree identity differs")
    receipt_dir = Path(__file__).resolve().parent / "acceptance"
    receipt = json.loads((receipt_dir / (slot + ".json")).read_text())
    require(receipt["source_commit"] == source and receipt["source_tree"] == tree,
            f"{slot}: acceptance used another source version")
    require(receipt["commands"] == data["acceptance_commands"] and receipt["exit_code"] == 0,
            f"{slot}: acceptance command record differs")
    digest = hashlib.sha256((receipt_dir / (slot + ".log")).read_bytes()).hexdigest()
    require(digest == receipt["output_sha256"], f"{slot}: acceptance log checksum differs")
    if execute:
        with tempfile.TemporaryDirectory(prefix=slot + "-") as temporary:
            work = Path(temporary) / project.name
            shutil.copytree(project, work, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
            for argv in data["acceptance_commands"]:
                print(f"{slot} $ {' '.join(argv)}", flush=True)
                subprocess.run(argv, cwd=work, check=True)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="execute each suite in an isolated copy")
    args = parser.parse_args()
    projects = sorted(ROOT.glob("*--2791--p[0-9][0-9]"), key=lambda p: p.name[-2:])
    rows = [verify(p, args.run) for p in projects]
    require([r["slot"] for r in rows] == [f"P{i:02}" for i in range(1, 17)], "Slot gap")
    research = sum(r["exploratory"] for r in rows)
    needs = sum(r["need_driven"] for r in rows)
    require(research >= 4 and needs >= 4, "Quota evidence missing")
    print(f"{len(rows)} projects, {research} research projects, {needs} documented needs")


if __name__ == "__main__":
    main()
