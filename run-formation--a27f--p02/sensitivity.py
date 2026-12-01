"""Held-out seeds for the unexpected byte crossover and other model sensitivities."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from study import paired


def cases():
    # Compare the same generated files across merge fan-ins on fresh seeds.
    for fan_in in (2, 4, 8, 16):
        for size in (992, 1024, 1056):
            for seed in range(8, 16):
                yield "uniform", size, seed, 32, fan_in, 32
    # Constant N/M, different absolute RAM budgets.
    for slots in (16, 64):
        for seed in range(8, 16):
            yield "uniform", 128 * slots, seed, slots, 4, 32
    for width in (16, 31, 32, 33, 48, 64, 96, 128):
        yield "block-reverse", 8192, 0, 32, 4, width


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        for case in cases():
            for row in paired(Path(temp), *case):
                print(json.dumps(row, separators=(",", ":")))
