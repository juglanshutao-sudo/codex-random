"""Check this batch's published records and rerun its offline project verifiers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
import subprocess
import sys

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
EXPECTED = {f"P{i:02}" for i in range(1, 17)}


def check_records():
    records = {}
    for path in sorted(ROOT.glob("*--c345--p*/project.json")):
        meta = json.loads(path.read_text())
        slot = meta["slot"]
        assert slot not in records and meta["batch_id"] == BATCH.name, path
        assert meta["project_id"] == f"{BATCH.name}-{slot}" and meta["path"] == path.parent.name, slot
        for key in ("run", "review", "demo"):
            assert (path.parent / meta[key]).is_file(), (slot, key, meta[key])
        reviewers = set(meta["reviewers"])
        assert meta["owner"] not in reviewers and meta["reverified_by"], slot
        assert len(reviewers) >= (3 if meta["research"] else 1), slot
        reports = list((path.parent / "review").glob("P*-*.md"))
        for who in reviewers:
            assert any(who in report.read_text() for report in reports), (slot, who)
        assert any("final" in report.name for report in reports), slot
        assert (path.parent / "verify.py").is_file()
        records[slot] = (path.parent, meta)
    assert set(records) == EXPECTED, sorted(EXPECTED - set(records))
    assert sum(m["research"] for _, m in records.values()) >= 4
    assert sum(bool(m["demand_evidence"]) for _, m in records.values()) >= 4
    return records


def run_project(item, browser):
    slot, (directory, _) = item
    primary = ["verify.py", "--browser"] if slot == "P09" and browser else ["verify.py"]
    commands = [primary]
    commands.extend([p.name] for p in sorted(directory.glob("verify_*.py")))
    results = []
    for args in commands:
        proc = subprocess.run([sys.executable, "-B", *args], cwd=directory,
                              capture_output=True, text=True,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        results.append((args, proc))
    return slot, results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records-only", action="store_true",
                        help="check saved records and their relationships without running projects")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--browser", action="store_true",
                        help="also play both final auction branches in local Chromium")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    records = check_records()
    print("16 unique project records with linked evidence and independent reviewers")
    if args.records_only:
        return
    errors = 0
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for slot, results in pool.map(partial(run_project, browser=args.browser), sorted(records.items())):
            for args, result in results:
                print(f"{slot} {' '.join(args)}: exit {result.returncode}", flush=True)
                if result.returncode:
                    errors += 1
                    print(result.stdout + result.stderr)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
