"""Run regressions then regenerate every measured row into a temporary directory."""
import csv
import gzip
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from experiment import run

ROOT = Path(__file__).resolve().parent


def verify():
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                   cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory() as stage:
        stage = Path(stage)
        run(stage)
        for path in sorted(stage.iterdir()):
            reference = ROOT / "evidence" / "study" / path.name
            if path.name.endswith(".gz"):
                if gzip.decompress(path.read_bytes()) != gzip.decompress(reference.read_bytes()):
                    raise ValueError(f"原始逐局数据不同：{path.name}")
            elif path.read_bytes() != reference.read_bytes():
                raise ValueError(f"证据不同：{path.name}")
        with gzip.open(stage/"trials.csv.gz", "rt") as stream:
            groups = Counter((r["scenario"], r["seed"]) for r in csv.DictReader(stream))
        if len(groups) != 15 or set(groups.values()) != {4096}:
            raise ValueError("模拟组大小错误")
    print("Reproduced 61,440 trials and 3,015 paired CDF rows.")


if __name__ == "__main__":
    verify()
