"""Build the authored test against a local GoogleTest 1.15.2 source tree."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="googletest-1.15.2/googletest")
    parser.add_argument("outdir", type=Path)
    args = parser.parse_args()
    src = args.source.resolve()
    directory = args.outdir.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as build:
        binary = Path(build) / "ledger-test"
        subprocess.run([os.getenv("CXX", "c++"), "-std=c++17", "-pthread", "-I" + str(src / "include"),
                        "-I" + str(src), "batch_test.cc", str(src / "src/gtest-all.cc"),
                        str(src / "src/gtest_main.cc"), "-o", binary], cwd=here, check=True)
        for name, extra in [("normal", []), ("include-disabled", ["--gtest_also_run_disabled_tests"])]:
            path = directory / (name + ".xml")
            result = subprocess.run([binary, *extra, "--gtest_output=xml:" + str(path)], cwd=here,
                                    capture_output=True)
            if result.returncode != 1:
                raise RuntimeError(f"{name}: expected one or more failing tests, exit {result.returncode}")
            cases = list(ET.parse(path).iter("testcase"))
            if len(cases) != 4:
                raise RuntimeError(f"{name}: expected four cases")
            print(f"{name}: GoogleTest exit 1; cases {len(cases)}")
    manifest = (here / "history.json").read_bytes()
    (directory / "history.json").write_bytes(manifest)


if __name__ == "__main__":
    main()
