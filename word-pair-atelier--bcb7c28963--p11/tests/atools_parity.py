"""Optional parity check against a separately built clab/fast_align atools binary."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aligner import alignment, read_pairs, symmetrize
from storage import load_model


def pharaoh(edges):
    return " ".join(f"{i}-{j}" for i, j in sorted(edges))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("atools", type=Path)
    args = parser.parse_args()
    cases = []
    model = load_model(ROOT / "evidence/demo-model.json")
    for file in ["heldout.tsv", "coordination-probes.tsv"]:
        for src, tgt, _ in read_pairs(ROOT / "data" / file, gold=True):
            out = alignment(model, src, tgt)
            cases.append((out["forward_links"], out["reverse_links"]))

    rng = random.Random(7719)
    for _ in range(500):
        n, m = rng.randint(1, 8), rng.randint(1, 8)
        forward = [(rng.randrange(n), j) for j in range(m) if rng.random() < 0.8]
        reverse = [(i, rng.randrange(m)) for i in range(n) if rng.random() < 0.8]
        cases.append((forward, reverse))

    expected = [pharaoh(symmetrize(f, r, "grow-diag-final")[0]) for f, r in cases]
    with tempfile.TemporaryDirectory() as tmp:
        inputs = []
        for direction in [0, 1]:
            path = Path(tmp) / f"input-{direction}.align"
            path.write_text("".join(pharaoh(case[direction]) + "\n" for case in cases))
            inputs.append(path)
        command = [args.atools, "-i", inputs[0], "-j", inputs[1], "-c", "grow-diag-final"]
        lines = subprocess.check_output(command, text=True).splitlines()
        actual = [pharaoh(tuple(map(int, edge.split("-"))) for edge in line.split()) for line in lines]
        if len(actual) != len(expected):
            raise AssertionError("reference returned a different number of sentence alignments")
        for index, (mine, ref) in enumerate(zip(expected, actual)):
            if mine != ref:
                raise AssertionError(f"case {index}: local={mine}, atools={ref}")
    print(json.dumps({"command": "atools -c grow-diag-final", "heldout": 10, "probes": 5,
                      "random_cases": 500, "seed": 7719, "matches": len(cases),
                      "canonical_output_sha256": sha256(("\n".join(actual)+"\n").encode()).hexdigest()},
                     indent=2))


if __name__ == "__main__":
    main()
