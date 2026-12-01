"""Re-run the saved study, sample, new confidence outputs and exact benchmark."""
import filecmp
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
def call(*args):
    return subprocess.check_output([sys.executable, "-B", *map(str, args)], cwd=root)

with TemporaryDirectory(dir=root) as tmp:
    out = Path(tmp)
    call("spheres.py", "study", "--out", out/"study")
    comparison = filecmp.dircmp(root/"evidence/study", out/"study")
    assert not (comparison.left_only or comparison.right_only)
    assert all((root/"evidence/study"/p).read_bytes() == (out/"study"/p).read_bytes()
               for p in comparison.common_files)
    print(f"Registered study: {len(comparison.common_files)} matching files.")
    sim = call("spheres.py", "simulate", "--small", 1, "--large", 2, "--fraction", .25,
               "--n", 800, "--seed", 109000, "--out", out/"profiles.csv")
    assert sim == (root/"evidence/sample-simulation.json").read_bytes()
    assert (out/"profiles.csv").read_bytes() == (root/"evidence/profiles.csv").read_bytes()
    ci = call("spheres.py", "infer", out/"profiles.csv", "--small", 1, "--large", 2)
    assert ci == (root/"evidence/intervals-example.json").read_bytes()
    call("exact_risk.py", "--out", out/"exact.csv")
    assert (out/"exact.csv").read_bytes() == (root/"evidence/exact-risk.csv").read_bytes()
    print("Sample profiles, simulation, inference with intervals and exact benchmark: byte-identical.")
