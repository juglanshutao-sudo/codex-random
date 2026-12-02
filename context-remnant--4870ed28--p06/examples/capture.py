"""Collect independent raw coverage.py reports in scratch space, preserving source line numbers."""

import argparse
import json
import os
from pathlib import Path
import runpy
import shutil
import tempfile

import coverage

HERE = Path(__file__).resolve().parent
CASES = {
    "night": ("test_tariff.py::test_rate[night]|run", "night", 14),
    "storm": ("test_tariff.py::test_rate[storm]|run", "storm", 21),
    "staff": ("test_tariff.py::test_staff|run", "staff", 7),
}
RUNS = {
    "west": ["night", "storm"],
    "east": ["staff"],
    "full": ["night", "storm", "staff"],
    "retained": ["staff"],
}


def collect(names, target):
    cov = coverage.Coverage(config_file=False, branch=True, include=["*/tariff.py"], data_file=None)
    cov.start()
    try:
        subject = runpy.run_path("tariff.py")
        for name in names:
            context, kind, expected = CASES[name]
            cov.switch_context(context)
            assert subject["charge"](kind) == expected
            subject["trace_note"]()
    finally:
        cov.stop()
    cov.json_report(outfile=str(target), show_contexts=True, pretty_print=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(HERE / "source/tariff.py", tmp)
        previous = Path.cwd()
        try:
            os.chdir(tmp)
            for label, names in RUNS.items():
                collect(names, output / (label + ".json"))
        finally:
            os.chdir(previous)
    for name in RUNS:
        summary = json.loads((output / (name + ".json")).read_bytes())["totals"]
        print(f"{name}: {summary['covered_lines']} / {summary['num_statements']} statements")


if __name__ == "__main__":
    main()
