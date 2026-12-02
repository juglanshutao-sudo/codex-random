"""Re-run a slot (P01 ... P16), or the whole batch if no slots are supplied."""
from pathlib import Path
import argparse
import json
import os
import subprocess

BATCH = "20261201-2cf221aeab"
ROOT = Path(__file__).resolve().parents[3]


def main():
    slots = [f"P{i:02}" for i in range(1, 17)]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", help="space-separated project slots")
    wanted = parser.parse_args().slots or slots
    records = {}
    for path in ROOT.glob("*--2cf221aeab--p??/project.json"):
        record = json.loads(path.read_text())
        slot = record["slot"]
        if record["batch_id"] != BATCH or record["project_id"] != f"{BATCH}-{slot}" or slot in records:
            raise ValueError(f"inconsistent metadata: {path}")
        records[slot] = path.parent, record
    if sorted(records) != slots:
        raise ValueError("missing or unexpected project slots")
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
    for slot in wanted:
        if slot not in records:
            parser.error(f"unknown project slot {slot}")
        directory, meta = records[slot]
        for key in ("review", "demo", "validation", "development", "design"):
            if not (directory / meta[key]).is_file():
                raise ValueError(f"{slot} missing {key}: {meta[key]}")
        print(f"=== {slot} {meta['title']} ===", flush=True)
        subprocess.run(["bash", "verify.sh"], cwd=directory, env=env, check=True)


if __name__ == "__main__":
    main()
