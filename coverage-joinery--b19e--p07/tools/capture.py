"""Rebuild the bundled traces. Requires gcc, matching gcov, and gcovr 8.6."""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = {"negative": ["-2"], "range": ["7", "12"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("destination", type=Path, help="a new directory")
    ap.add_argument("--with-repeat", action="store_true", help="add a third, partially redundant shard")
    args = ap.parse_args()
    dest = args.destination.resolve()
    runs = dict(RUNS)
    if args.with_repeat:
        runs["repeat"] = ["7"]
    dest.mkdir()
    log = []

    def run(argv, cwd):
        result = subprocess.run(argv, cwd=cwd, check=True, text=True, capture_output=True)
        log.append(f"$ {' '.join(map(str, argv))}\n{result.stdout}{result.stderr}")

    with tempfile.TemporaryDirectory(prefix="joinery-capture-") as tmp:
        for shard in [*runs, "combined"]:
            build = Path(tmp) / shard
            build.mkdir()
            shutil.copy(ROOT / "examples/grade.c", build)
            run(["gcc", "-O0", "--coverage", "grade.c", "-o", "grade"], build)
            for args in runs.values() if shard == "combined" else [runs[shard]]:
                run(["./grade", *args], build)
            run(["gcov", "-bc", "grade.c"], build)
            shutil.copy(build / "grade.c.gcov", dest / f"{shard}.gcov")
            if shard != "combined":
                version = "1.x" if shard == "negative" else "2.0"
                run([sys.executable, "-m", "gcovr", "--lcov-test-name", shard,
                     "--lcov-format-version", version, "--lcov", "raw.info"], build)
                raw = (build / "raw.info").read_text()
                (dest / f"{shard}.raw.info").write_text(raw)
                original = f"SF:{build}/grade.c\n"
                assert raw.count(original) == 1
                (dest / f"{shard}.info").write_text(raw.replace(original, "SF:examples/grade.c\n"))
        for argv in [["gcc", "--version"], ["gcov", "--version"], [sys.executable, "-m", "gcovr", "--version"]]:
            run(argv, Path(tmp))
    (dest / "commands.txt").write_text("\n".join(log))


if __name__ == "__main__":
    main()
