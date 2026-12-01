"""Run the prespecified comparisons. JSON Lines on stdout is deterministic."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from runsort import METHODS, SHAPES, external_sort, generate, records


def paired(directory, shape, size, seed, slots=32, fan_in=4, width=32):
    src = directory / "input.bin"
    generate(src, shape, size, seed, width)
    with src.open("rb") as stream:
        expected = sorted(records(stream), key=lambda item: item[0])
    for method in METHODS:
        dst = directory / "result.bin"
        stats = external_sort(src, dst, method, slots, fan_in)
        with dst.open("rb") as stream:
            if list(records(stream)) != expected:
                raise ValueError("file result disagrees with stable-sort oracle")
        row = {"shape": shape, "size": size, "seed": seed, "width": width, **stats}
        row["sha256"] = hashlib.sha256(dst.read_bytes()).hexdigest()
        yield row


def policy_cases():
    for shape in SHAPES:
        seeds = range(8) if shape in ("uniform", "four-keys") else (0,)
        for seed in seeds:
            yield shape, 8192, seed, 32, 4, 32
    for size in (512, 513, 992, 1024, 1056):
        for seed in range(8):
            yield "uniform", size, seed, 32, 4, 32


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    with TemporaryDirectory() as tmp:
        for args in policy_cases():
            for row in paired(Path(tmp), *args):
                print(json.dumps(row, separators=(",", ":")))
