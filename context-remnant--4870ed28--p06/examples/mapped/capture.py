"""Generate genuine local/express shards, a full run and a retained-only rerun."""

import argparse
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

import coverage

HERE = Path(__file__).resolve().parent
APP = HERE.parents[1] / "run.py"
RUNS = {"local": ("keep",), "express": ("drop",), "all": ("keep", "drop"), "retained": ("keep",)}


def capture(output, contexts):
    cov = coverage.Coverage(config_file=False, data_file=None, include=["*/rates.py"])
    cov.start()
    try:
        quote = runpy.run_path("rates.py")["quote"]
        for name in contexts:
            cov.switch_context(name)
            if name == "keep":
                assert quote("local") == 2
            else:
                assert quote("express") == 11
    finally:
        cov.stop()
    cov.json_report(show_contexts=True, outfile=str(output))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output.resolve()
    if out.exists() or out.is_symlink():
        raise SystemExit(f"Choose a new output directory: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as work:
        temp = Path(work)
        bundle = temp / "reports"
        bundle.mkdir()
        shutil.copy(HERE / "source/rates.py", temp)
        original = Path.cwd()
        try:
            os.chdir(temp)
            reports = [bundle / (label + ".json") for label in RUNS]
            for report, contexts in zip(reports, RUNS.values()):
                capture(report, contexts)
            subprocess.run([sys.executable, "-B", str(APP), "pin", *reports,
                            "--source-root", temp, "-o", bundle / "capture.lock.json"], check=True)
        finally:
            os.chdir(original)
        bundle.rename(out)
