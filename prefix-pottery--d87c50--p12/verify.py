"""Rebuild the published demo in scratch, check every artifact and run conformance tests."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from audit_sweep import sweep
from demo import build
from pottery import optimal_lengths


def main():
    root = Path(__file__).resolve().parent
    subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-v"], cwd=root, check=True)
    counts = dict(enumerate([270, 20, 10, 0, 1, 6, 1]))
    for cap, expected in [(3,634), (4,382), (5,374)]:
        lengths = optimal_lengths(counts, cap)
        actual = sum(counts[s] * d for s, d in lengths.items())
        if actual != expected:
            raise RuntimeError(f"published example expected {expected} bits, got {actual}")
        print(f"published histogram, cap {cap}: {actual} bits")
    with TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        build(scratch)
        files = sorted(p.name for p in scratch.iterdir())
        if files != sorted(p.name for p in (root / "examples").iterdir()):
            raise RuntimeError("example file inventory mismatch")
        for name in files:
            if (scratch / name).read_bytes() != (root / "examples" / name).read_bytes():
                raise RuntimeError(f"published example mismatch: {name}")
        print(f"{len(files)} published artifacts rebuilt byte-for-byte")
        sweep(scratch)
        for name in ("audit-models.json", "audit-costs.csv"):
            if (scratch / name).read_bytes() != (root / "evidence" / name).read_bytes():
                raise RuntimeError(f"independent audit output mismatch: {name}")


if __name__ == "__main__":
    main()
