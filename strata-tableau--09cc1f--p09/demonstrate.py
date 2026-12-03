"""Exercise the public CLI, store user-visible outputs, and time core extraction."""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import random
import shlex
import statistics
import subprocess
import sys
from time import perf_counter

from tableau import snapshot

HERE = Path(__file__).resolve().parent


def benchmark():
    measurements = []
    width, pairs, seed = 12, 480, 913
    rng = random.Random(seed)
    lines = ["\t".join(["input", "candidate", "winner", *(f"C{i+1}" for i in range(width))])]
    for i in range(pairs):
        col = rng.randrange(width)
        for name, is_winner, penalty in [("a", 1, (col + 1) % width), ("b", 0, col)]:
            counts = [0] * width
            counts[penalty] = 1
            lines.append("\t".join([f"g{i}", name, str(is_winner), *map(str, counts)]))
    source = "\n".join(lines) + "\n"
    for _ in range(5):
        start = perf_counter()
        document = snapshot(source)
        measurements.append(round(perf_counter() - start, 6))
    analysis = document["analysis"]
    assert analysis["status"] == "conflict" and len(analysis["core"]) == width
    return {"description": "cyclic ring of 12 requirements with repeated pairs; parse, solve, explain and hash",
            "python": platform.python_version(), "system": platform.system(), "machine": platform.machine(),
            "seed": seed, "source_digest": hashlib.sha256(source.encode()).hexdigest(),
            "candidates": pairs*2, "comparisons": pairs, "constraints": width,
            "core_comparisons": len(analysis["core"]), "seconds": measurements,
            "median_seconds": statistics.median(measurements)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    folder = parser.parse_args().out.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    output = []
    def run(*args, expected=0, export=None):
        proc = subprocess.run([sys.executable, "-B", str(HERE/"strata.py"), *map(str, args)],
                              cwd=folder, capture_output=True, text=True)
        assert proc.returncode == expected, (args, proc.returncode, proc.stderr)
        if export:
            (folder/export).write_text(proc.stdout, encoding="utf-8")
        output.append(f"$ python -B strata.py {shlex.join([str(x) for x in args])}\n"
                      + proc.stdout + proc.stderr + f"[exit {proc.returncode}]\n")
        return proc.stdout

    (folder/"lesson.tsv").write_bytes((HERE/"examples/lesson.tsv").read_bytes())
    run("solve", "lesson.tsv", "--save", "lesson.json", export="lesson.txt")
    run("oracle", "lesson.tsv")
    run("revise", "lesson.tsv", "--input", "/pa/", "--set", "[p]", "Parse", "0",
        "--set", "[pa]", "Parse", "1", "--winner", "[p]", "--out", "disputed.tsv")
    run("solve", "disputed.tsv", "--save", "disputed.json", export="disputed.txt", expected=1)
    run("oracle", "disputed.tsv", expected=1)
    run("replay", "disputed.json", expected=1)
    conflict = json.loads((folder/"disputed.json").read_text())["analysis"]
    assert [(p["winner_line"], p["rival_line"]) for p in conflict["core"]] == [(2, 3), (7, 6)]
    run("revise", "disputed.tsv", "--input", "/pa/", "--winner", "[pa]", "--out", "restored.tsv")
    run("solve", "restored.tsv", "--save", "restored.json", export="restored.txt")
    run("replay", "restored.json")
    run("oracle", "restored.tsv")
    (folder/"transcript.txt").write_text("\n".join(output), encoding="utf-8")
    (folder/"performance.json").write_text(json.dumps(benchmark(), indent=2) + "\n", encoding="utf-8")
    print(f"{len(output)} CLI actions verified; see {folder}")


if __name__ == "__main__":
    main()
