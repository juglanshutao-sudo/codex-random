"""Check the batch manifest, local evidence and independence of recorded reviewers."""
import argparse
import itertools
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
RESEARCH_ROLES = {"question", "method", "reproduction"}


def contained(base, relative):
    if not isinstance(relative, str) or not relative:
        raise ValueError(f"Missing path relative to {base}")
    path = (base / relative).resolve()
    if Path(relative).is_absolute() or not path.is_relative_to(base):
        raise ValueError(f"Path leaves {base}: {relative}")
    return path


def inspect(row, root, history):
    slot = row["slot"]
    if row["project_id"] != f"{BATCH}-{slot}":
        raise ValueError("Incorrect project identity")
    directory = contained(root, row["path"])
    if row["status"] != "accepted":
        return False
    meta = json.loads((directory / "project.json").read_text())
    if meta["project_id"] != row["project_id"] or meta["batch_id"] != BATCH:
        raise ValueError("Project metadata disagrees with manifest")
    for path in ["README.md", *row["evidence"]]:
        if not contained(directory, path).is_file():
            raise ValueError(f"Missing evidence {path}")
    if not row["evidence"]:
        raise ValueError("Missing execution evidence")
    if row["demand"] and not contained(directory, row["demand"]).is_file():
        raise ValueError("Missing demand source record")
    reviews = row["reviews"]
    independent = {r["agent"] for r in reviews}
    if row["owner"] in independent or any(not r.startswith("/root/") for r in independent):
        raise ValueError("Invalid independent reviewer identity")
    if len(independent) < (3 if row["research"] else 1):
        raise ValueError("Too few distinct reviewers")
    if row["research"]:
        roles = {r["role"] for r in reviews}
        candidates = [{r["agent"] for r in reviews if r["role"] == role} for role in sorted(RESEARCH_ROLES)]
        distinct_panel = any(len(set(panel)) == 3 for panel in itertools.product(*candidates))
        if not RESEARCH_ROLES <= roles or not distinct_panel:
            raise ValueError("Research review responsibilities have not been separated")
    report_paths = set()
    report_texts = set()
    for r in reviews:
        report = contained(directory, r["report"])
        if not report.is_file() or r["result"] != "pass":
            raise ValueError(f"Unclosed review from {r['agent']}")
        if report in report_paths:
            raise ValueError(f"Multiple signoffs use the same report: {r['report']}")
        text = report.read_text(encoding="utf-8")
        if text in report_texts:
            raise ValueError(f"Duplicate signoff text in {r['report']}")
        report_paths.add(report)
        report_texts.add(text)
        agent = r["agent"]
        if not re.search(rf"(?<![A-Za-z0-9_/-]){re.escape(agent)}(?![A-Za-z0-9_/-])", text):
            raise ValueError(f"Report {r['report']} does not identify reviewer {agent}")
        revision = r["commit"]
        if not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError("Review is missing an exact revision")
        if not re.search(rf"(?<![A-Za-z0-9_]){revision}(?![A-Za-z0-9_])", text):
            raise ValueError(f"Report {r['report']} does not identify revision {revision}")
        if history:
            subprocess.run(["git", "cat-file", "-e", f"{revision}:{row['path']}"], cwd=root, check=True)
    if history:
        validated = row["validated_commit"]
        if validated not in {r["commit"] for r in reviews}:
            raise ValueError("No reviewer checked the designated final revision")
        changes = subprocess.check_output(
            ["git", "diff", "--name-only", "-z", validated, "--", row["path"]],
            cwd=root
        ).decode().split("\0")
        for changed in filter(None, changes):
            local = Path(changed).relative_to(row["path"])
            if local.parts[0] == "reviews" or str(local) in {"project.json", "README.md"}:
                continue
            raise ValueError(f"Artifact changed after independent review: {local}")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true", help="require the reviewed project trees in the Git object database")
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    rows = json.loads((HERE / "batch.json").read_text())["projects"]
    if [r["slot"] for r in rows] != [f"P{i:02d}" for i in range(1, 17)]:
        raise ValueError("Expected exactly P01 to P16 in slot order")
    if len({r["path"] for r in rows}) != 16 or len({r["owner"] for r in rows}) != 16:
        raise ValueError("Each project needs its own path and owner")
    accepted = []
    for row in rows:
        try:
            if inspect(row, ROOT, args.history):
                accepted.append(row)
        except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
            raise ValueError(f"{row['slot']}: {exc}") from exc
    research = sum(bool(r["research"]) for r in accepted)
    demand = sum(bool(r["demand"]) for r in accepted)
    print(f"{len(rows)} slots; {len(accepted)} accepted; {research} research; {demand} evidenced demand.")
    if args.require_complete and (len(accepted) < 16 or research < 4 or demand < 4):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
