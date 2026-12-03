"""Check this batch's identity, ownership and delivery links in a complete checkout."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def main():
    metadata = sorted((ROOT / "projects").glob("*--386df166--p*/project.json"))
    rows = sorted((read(path) for path in metadata), key=lambda item: item["slot"])
    slots = [f"P{i:02d}" for i in range(1, 17)]
    if [r["slot"] for r in rows] != slots:
        raise SystemExit("The sixteen expected slots are not all present")
    owners = {r["owner"] for r in rows}
    if len(owners) != 16:
        raise SystemExit("Each project must have a distinct lead")
    study_count = 0
    demand_count = 0
    catalogue_file = ROOT / "_lab/catalog/projects.json"
    catalogue = {r["path"]: r for r in read(catalogue_file)} if catalogue_file.exists() else {}
    for row in rows:
        directory = ROOT / row["project_path"]
        source = directory / "project.json"
        if not source.is_file() or row["batch_id"] != BATCH or row["project_id"] != f'{BATCH}-{row["slot"]}':
            raise ValueError(f'Invalid record for {row["slot"]}')
        review = set(row["reviewers"])
        if row["owner"] in review or len(review) < (3 if row["research"] else 1):
            raise ValueError(f'Missing independent reviewer for {row["slot"]}')
        targets = ["README.md", row["demo"], row["review"], row["references"]]
        if row["demand_evidence"]:
            targets.append(row["demand_evidence"])
            demand_count += 1
        for target in targets:
            path = (directory / target).resolve()
            if directory not in path.parents or not path.is_file() or not path.stat().st_size:
                raise ValueError(f'Broken project-local target {path}')
        study_count += bool(row["research"])
        if "--catalog" in sys.argv:
            entry = catalogue[row["project_path"]]
            if entry["project_id"] != row["project_id"] or entry["source_sha256"] != sha256(source.read_bytes()).hexdigest():
                raise ValueError(f'Stale catalogue entry for {row["slot"]}')
        print(row["slot"], row["version"], len(review), row["demo"])
    if min(study_count, demand_count) < 4:
        raise SystemExit("Quota evidence is incomplete")
    print(f"Verified {len(rows)} records, {study_count} research and {demand_count} marked demand-backed projects.")

if __name__ == "__main__":
    main()
