"""Time the indicated CLI on a compact image made of a repeated FILL word."""
import argparse
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--blocks", type=int, default=1 << 20)
parser.add_argument("--cli", type=Path, default=Path(__file__).resolve().parents[1] / "sparsemap.py")
args = parser.parse_args()
if not 1 <= args.blocks < 1 << 32:
    parser.error("expected 1 to 4294967295 blocks")
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "fill.simg"
    path.write_bytes(struct.pack("<I4H4I2H2I", 0xed26ff3a, 1, 0, 28, 12, 4096,
                                 args.blocks, 1, 0, 0xcac2, 0, args.blocks, 16) + b"word")
    start = time.monotonic()
    run = subprocess.run([sys.executable, str(args.cli), "verify", str(path)],
                         capture_output=True, check=True)
    elapsed = time.monotonic() - start
    print(f"file_bytes={path.stat().st_size}, logical_bytes={args.blocks * 4096}, "
          f"wall_seconds={elapsed:.4f}")
    print(run.stdout.decode().strip())
