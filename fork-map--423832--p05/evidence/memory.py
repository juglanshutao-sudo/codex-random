"""Measure Python allocations while hashing a sparse, known-zero resource fork."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import struct
import sys
import tempfile
import tracemalloc

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--module", type=Path, default=Path(__file__).resolve().parents[1] / "forkmap.py")
cli.add_argument("--mib", type=int, default=48)
args = cli.parse_args()
spec = importlib.util.spec_from_file_location("measured_forkmap", args.module)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
mib = 1024 * 1024
if not 1 <= args.mib <= 4095:
    cli.error("resource length must fit in an AppleDouble 32-bit field")
length = args.mib * mib
expected = hashlib.sha256()
zeros = bytes(mib)
for _ in range(args.mib):
    expected.update(zeros)
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    (folder / "disk").touch()
    with (folder / "._disk").open("wb") as f:
        f.write(struct.pack(">II16sHIII", 0x51607, 0x20000, b"", 1, 2, 38, length))
        f.truncate(38 + length)
    tracemalloc.start()
    report = module.scan(folder, limit=length + 38)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    actual = report["sidecars"][0]["entries"][0]["sha256"]
    assert actual == expected.hexdigest()
print("source_sha256", hashlib.sha256(args.module.read_bytes()).hexdigest())
print("resource_mib", args.mib, "peak_python_bytes", peak, "fork_sha256", actual)
