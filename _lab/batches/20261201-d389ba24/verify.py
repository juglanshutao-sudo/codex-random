"""Validate this batch's published metadata, evidence, review coverage and test suites."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name


def check_project(slot, run_tests):
    paths = list(ROOT.glob(f"*--d389ba24--{slot.lower()}"))
    if len(paths) != 1:
        raise ValueError(f"{slot} has {len(paths)} project directories")
    project = paths[0]
    record = json.loads((project / "project.json").read_text())
    if (record["project_id"], record["owner"], record["path"]) != (
        f"{BATCH}-{slot}", "/root/" + slot.lower(), project.name
    ):
        raise ValueError(f"{slot} identity mismatch")
    if record["batch_id"] != BATCH or record["slot"] != slot:
        raise ValueError(f"{slot} inconsistent batch or slot")
    for path in [record["demo"], record["review"], *record["review_sources"],
                 *record["evidence"], *record["quota"]["evidence"]]:
        if not (project / path).is_file():
            raise FileNotFoundError(project / path)
    reviews = sorted((project / "reviews").glob("[ABCD].md"))
    required = 3 if slot <= "P04" else 1
    if len(reviews) < required or len({*record["review_sources"]}) < required:
        raise ValueError(f"{slot} requires {required} independent reports")
    source = sorted(f for f in project.rglob("*.py") if "__pycache__" not in f.parts)
    digest = hashlib.sha256()
    for f in source:
        digest.update(f.relative_to(project).as_posix().encode() + b"\0" + f.read_bytes())
    if run_tests:
        python = os.environ.get("GDAL_PYTHON", "/usr/bin/python3") if slot == "P05" else sys.executable
        env = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        if slot == "P11" and os.environ.get("MUSIC21_PATH"):
            env["PYTHONPATH"] = os.environ["MUSIC21_PATH"]
        result = subprocess.run(
            [python, "-B", "-m", "unittest", "discover", "-v"],
            cwd=project, capture_output=True, text=True,
            env=env,
        )
        if result.returncode or "Ran 0 tests" in result.stderr:
            raise RuntimeError(f"{slot} test failure\n{result.stdout}{result.stderr}")
        test_line = next(line for line in result.stderr.splitlines() if line.startswith("Ran "))
        print(f"{slot} {test_line} · {result.stderr.strip().splitlines()[-1]}", flush=True)
    return {"slot": slot, "python_source_sha256": digest.hexdigest(),
            "reviews": [f.name for f in reviews], "research": record["research"],
            "demand": record["demand"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tests", action="store_true", help="run each project's unit suite")
    args = parser.parse_args()
    receipt = [check_project(f"P{i:02}", args.tests) for i in range(1, 17)]
    if any(sum(bool(row[tag]) for row in receipt) < 4 for tag in ("research", "demand")):
        raise ValueError("Batch quota not met")
    gallery = HERE / "gallery.md"
    for href in re.findall(r"\[[^\]]+\]\(([^)]+)\)", gallery.read_text()):
        if "://" not in href and not (HERE / href.split("#")[0]).exists():
            raise FileNotFoundError(href)
    print(json.dumps(receipt, indent=2))
