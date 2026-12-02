"""Check the committed paired study and validate a freshly replayed demonstration."""
import csv
from itertools import product
import json
from pathlib import Path
import sys

from alignment import cost, full, replay, seam
from benchmark import FAMILIES, sample


def verify_study(file, sizes, seeds, repeats):
    with Path(file).open(newline="") as f:
        rows = list(csv.DictReader(f))
    expected = set(product(FAMILIES, sizes, seeds, ("full", "seam"),
                           [("time_ns", t) for t in range(1, repeats + 1)] + [("peak_bytes", 1)]))
    refs = {}
    for row in rows:
        cohort = (row["family"], int(row["n"]), int(row["seed"]))
        method = row["method"]
        key = (*cohort, method, (row["metric"], int(row["trial"])))
        if key not in expected or int(row["value"]) < 1:
            raise ValueError(f"unexpected, duplicate or invalid observation: {row}")
        expected.remove(key)
        if cohort not in refs:
            old, new = sample(*cohort)
            scripts = {"full": full(old, new), "seam": seam(old, new)}
            if any(replay(old, script) != new for script in scripts.values()):
                raise ValueError(f"unreplayable script at {cohort}")
            if cost(scripts["full"]) != cost(scripts["seam"]):
                raise ValueError(f"unequal costs at {cohort}")
            refs[cohort] = len(old), len(new), scripts
        m, n, scripts = refs[cohort]
        observed = tuple(int(row[k]) for k in ("old_len", "new_len", "cost", "columns", "same_path", "replay_ok"))
        actual = (m, n, cost(scripts[method]), len(scripts[method]), int(scripts["full"] == scripts["seam"]), 1)
        if observed != actual:
            raise ValueError((cohort, observed, actual))
    if expected:
        raise ValueError(f"{len(expected)} missing trials")
    print(f"{file}: {len(rows)} observations, {len(refs)} input pairs verified")


def main():
    verify_study("evidence/raw.csv", (64, 128, 256), (11, 23, 47), 5)
    verify_study("evidence/confirmation.csv", (256,), (29, 83), 3)
    if json.loads(Path(sys.argv[1]).read_text()) != Path("examples/after.txt").read_text().split():
        raise ValueError("demo replay disagrees with actual target")
    print("demonstration replay verified")


if __name__ == "__main__":
    main()
