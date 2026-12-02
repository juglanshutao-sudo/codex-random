"""Measure exact totals on a two-color repeated-assembly hierarchy."""
import argparse
import csv
import io
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]


def ref(color, child):
    return f"1 {color} 0 0 0 1 0 0 0 1 0 0 0 1 {child}\n"


def model(depth):
    text = "0 FILE root.ldr\n" + ref(1, "a0.ldr") + ref(4, "a0.ldr")
    for i in range(depth):
        text += f"0 FILE a{i}.ldr\n" + ref(16, f"a{i+1}.ldr") * 2
    return text + f"0 FILE a{depth}.ldr\n" + ref(16, "3004.dat") + ref(15, "3020.dat")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", type=Path, default=ROOT/"brickbill.py")
    parser.add_argument("--depth", type=int, nargs="+", default=[14,35])
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        path = Path(folder)/"repeat.mpd"
        for depth in args.depth:
            path.write_text(model(depth))
            start = perf_counter()
            proc = subprocess.run([sys.executable, "-B", str(args.program), str(path),
                                   "--catalog", str(ROOT/"examples/dock-parts.txt"), "--format", "csv"],
                                  capture_output=True, text=True)
            elapsed = perf_counter() - start
            print(f"depth={depth} bytes={path.stat().st_size} runtime_seconds={elapsed:.4f} exit={proc.returncode}")
            if proc.returncode:
                print(proc.stderr.strip())
                continue
            counts = {(r["part"],r["color"]):int(r["required"]) for r in csv.DictReader(io.StringIO(proc.stdout))}
            assert counts == {("3004.dat","1"):2**depth, ("3004.dat","4"):2**depth,
                              ("3020.dat","15"):2**(depth+1)}
            print(f"3 exact rows; individual parts={sum(counts.values())}")


if __name__ == "__main__":
    main()
