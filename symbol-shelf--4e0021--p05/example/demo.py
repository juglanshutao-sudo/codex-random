#!/usr/bin/env python3
"""Build two original releases, relocate the shelf, and look up a source line."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

PROJECT = Path(__file__).resolve().parents[1]
CLI = PROJECT / "shelf.py"


def run(args, cwd):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True, check=True).stdout


def build(directory, label, factor=4, use_id=True, with_link=True):
    own = directory / label
    own.mkdir(parents=True)
    original = (PROJECT / "example/meter.c").read_text()
    (own / "meter.c").write_text(original.replace("4 * tick", f"{factor} * tick"))
    run(["gcc", "-g", "-O0", "-no-pie", "-fdebug-prefix-map=" + str(own) + "=/src",
         "-Wl,--build-id=" + ("sha1" if use_id else "none"), "meter.c", "-o", "meter"], own)
    symbols = run(["nm", "-n", "meter"], own).splitlines()
    address = next(line.split()[0] for line in symbols if line.split()[-1] == "scale_ticks")
    run(["objcopy", "--only-keep-debug", "meter", "meter.debug"], own)
    run(["strip", "--strip-unneeded", "meter"], own)
    if with_link:
        run(["objcopy", "--add-gnu-debuglink=meter.debug", "meter"], own)
    return address


def demo(directory):
    directory.mkdir()
    first = build(directory, "release")
    build(directory, "older", factor=3)
    with open(directory / "release/meter.debug", "rb") as stream:
        assert stream.read(4) == b"\x7fELF"
    # Remove the conventional debuglink neighbor. Only the new shelf will carry it.
    (directory / "incoming").mkdir()
    (directory / "release/meter.debug").rename(directory / "incoming/right.debug")
    args = [sys.executable, str(CLI)]
    stdout = run(args + ["pack", "--binary", "release/meter", "--candidate",
                         "older/meter.debug", "incoming/right.debug", "--out", "shelf"], directory)
    report = json.loads(stdout)
    (directory / "shelf").rename(directory / "relocated")
    result = json.loads(run(args + ["resolve", "--shelf", "relocated", "--binary",
                                    "release/meter", first], directory))
    plain = run(["addr2line", "-e", "release/meter", first], directory).strip()
    assert result[0]["function"] == "scale_ticks" and result[0]["source"] == "/src/meter.c:4"
    assert plain.startswith("??:")
    executed = run(["./release/meter"], directory).strip()
    assert executed == "42"
    return dict(command_output=executed, stripped_without_companion=plain,
                match=report, resolved=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new working directory to keep the built sample")
    args = parser.parse_args()
    try:
        print(json.dumps(demo(args.destination.resolve()), indent=2))
    except (OSError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"demo: {exc}\n")
