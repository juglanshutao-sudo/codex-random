"""Check the delivered batch, its project evidence, and optionally the shared catalogue."""
import argparse
import hashlib
import json
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def require(condition, error):
    if not condition:
        raise SystemExit(error)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def contained(project, name):
    entry = (project / name).resolve()
    return entry.is_relative_to(project) and entry.exists()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", action="store_true", help="check the merged catalogue")
    args = parser.parse_args()
    catalogue = {}
    if args.catalog:
        rows = load(ROOT / "_lab/catalog/projects.json")
        batch_rows = [row for row in rows if row.get("batch_id") == BATCH.name]
        catalogue = {row["project_id"]: row for row in batch_rows}
        require(len(batch_rows) == len(catalogue) == 16, "expected 16 unique catalogue records")

    metas = sorted(ROOT.glob("*--0c9c--p*/project.json"), key=lambda p: p.parent.name[-2:])
    require(len(metas) == 16, f"expected 16 project records, found {len(metas)}")
    research = demand = 0
    for index, meta in enumerate(metas, 1):
        data = load(meta)
        slot = f"P{index:02}"
        pid = f"{BATCH.name}-{slot}"
        directory = meta.parent
        require(data["project_id"] == pid and data["batch_id"] == BATCH.name, f"{slot}: ID mismatch")
        require(data["project_path"] == directory.name and data["slot"] == slot, f"{pid}: slot mismatch")
        require(data["owner"] == f"/root/p{index:02}", f"{pid}: owner mismatch")
        require(data["run"] and contained(directory, "README.md"), f"{pid}: missing usage")
        for key in ("demo", "review"):
            require(contained(directory, data[key]), f"{pid}: missing {key}")

        reviewers = data["independent_reviewers"]
        reports = data["review_evidence"]
        require(len(set(reviewers)) == len(reviewers) == len(reports), f"{pid}: review metadata mismatch")
        require(len(reviewers) >= (3 if data["exploratory"] else 1), f"{pid}: too few reviews")
        require(data["owner"] not in reviewers, f"{pid}: self-review")
        for report in reports:
            require(contained(directory, report) and (directory / report).is_file(), f"{pid}: missing {report}")
        research += int(data["exploratory"])
        demand += int(data["demand_driven"])

        if args.catalog:
            row = catalogue.get(pid, {})
            signature = hashlib.sha256(meta.read_bytes()).hexdigest()
            require(row.get("path") == directory.name and row.get("source_sha256") == signature,
                    f"{pid}: stale or missing catalogue record")
        print(f"{pid}  {data['category']}  {len(reviewers)} independent reviewer(s)  {data['demo']}")

    require(min(research, demand) >= 4, "batch quotas are incomplete")
    print(f"{len(metas)} project records; {research} research and {demand} demand-driven.")


if __name__ == "__main__":
    main()
