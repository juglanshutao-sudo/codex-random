"""Check delivered artifacts, independent review bindings and the public catalog."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-code", action="store_true",
                        help="also compare product files with reviewed commit (Git history required)")
    parser.add_argument("--catalog", action="store_true",
                        help="also verify metadata hashes in the public index")
    args = parser.parse_args()
    candidates = read(HERE / "candidates.json")["selected"]
    slots = [c["slot"] for c in candidates]
    if slots != [f"P{i:02d}" for i in range(1, 17)] or len({c["path"] for c in candidates}) != 16:
        raise SystemExit("Expected sixteen ordered and distinct project paths.")
    catalog = {row["path"]: row for row in read(ROOT / "_lab/catalog/projects.json")} if args.catalog else {}
    complete = experiments = needs = 0
    for candidate in candidates:
        directory = ROOT / candidate["path"]
        path = directory / "project.json"
        record = read(path)
        if record["batch_id"] != BATCH or record["slot"] != candidate["slot"]:
            raise SystemExit(f"Identity mismatch: {path}")
        if not record.get("acceptances"):
            print(record["slot"], "awaiting independent acceptance")
            continue
        def require(ok, message):
            if not ok:
                raise SystemExit(f"{record['slot']} {message}")
        for entry in ["README.md", record["demo"], record["review"]]:
            require((directory / entry).is_file(), f"missing {entry}")
        charter = read(directory / "charter.json")
        require(len(charter.get("refs", [])) >= 3, "fewer than three documented references")
        require(record["status"] == "已通过独立复验", "acceptance status")
        reviews = record["acceptances"]
        require(len({r["reviewer"] for r in reviews}) >= (3 if record["research"] else 1), "independent reviewer count")
        for review in reviews:
            require(review["reviewer"] != record["owner"] and (directory / review["file"]).is_file(), "reviewer or review path")
            require(review["code"] == record["verified_code"], "review version binding")
            require(review["code"][:12] in (directory / review["file"]).read_text(encoding="utf-8"),
                    "review text does not identify the checked revision")
        if args.check_code:
            ref = record["verified_code"]
            differences = subprocess.run(
                ["git", "diff", "--name-only", ref, "HEAD", "--", candidate["path"],
                 ":(exclude)" + path.relative_to(ROOT).as_posix()], cwd=ROOT,
                check=True, capture_output=True, text=True).stdout
            require(not differences, "product changed after reviewed revision: " + differences)
        if args.catalog:
            row = catalog.get(candidate["path"], {})
            require(row.get("source_sha256") == hashlib.sha256(path.read_bytes()).hexdigest(), "catalog metadata digest")
        complete += 1
        experiments += record["research"]
        needs += record["demand_driven"]
        print(record["slot"], record["verified_code"][:12], len(reviews), record["demo"])
    print(f"{complete}/16 independently accepted, {experiments} research, {needs} demand-driven")
    return 0 if complete == 16 and experiments >= 4 and needs >= 4 else 1


if __name__ == "__main__":
    raise SystemExit(main())
