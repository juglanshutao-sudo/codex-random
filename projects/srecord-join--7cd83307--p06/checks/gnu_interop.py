"""Two-way, reproducible GNU BFD compatibility exercise. Run from any directory."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, str(ROOT / "mosaic.py")]


def invoke(directory, *args, expect=0):
    proc = subprocess.run(args, cwd=directory, capture_output=True, text=True)
    if proc.returncode != expect:
        raise RuntimeError(f"{args}: expected {expect}, got {proc.returncode}\n{proc.stdout}{proc.stderr}")
    return proc.stdout


def exercise(base, size, chunk, directory):
    seed = bytes((n * 37 + (n >> 6)) & 255 for n in range(size))
    (directory / "seed.bin").write_bytes(seed)
    invoke(directory, "objcopy", "-I", "binary", "-O", "srec", "--change-addresses", hex(base),
           "--srec-len", "19", "seed.bin", "gnu.srec")
    invoke(directory, *CLI, "gnu.srec", "--record-bytes", str(chunk), "-o", "ours.srec", "--report", "join.json")
    invoke(directory, "objcopy", "-I", "srec", "-O", "binary", "ours.srec", "read.bin")
    assert (directory / "read.bin").read_bytes() == seed
    invoke(directory, *CLI, "gnu.srec", "--compare", "ours.srec", "--report", "comparison.json")
    compare = json.loads((directory / "comparison.json").read_text())
    info = json.loads((directory / "join.json").read_text())
    assert compare["comparison"]["match"]
    assert info["ranges"] == [{"start": f"0x{base:08X}", "end_exclusive": f"0x{base + size:08X}", "bytes": size}]
    assert int(info["entry"], 16) == base
    lines = (directory / "ours.srec").read_text().splitlines()
    return {"base": hex(base), "size": size, "input_tool": "GNU objcopy", "payload_per_record": chunk,
            "data_record": lines[1][:2], "count": lines[-2], "termination": lines[-1],
            "semantic_match": True, "extracted_sha256": hashlib.sha256(seed).hexdigest()}


def run():
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        vectors = [(0x1070, 51, 7), (0xffa0, 160, 31), (0xffff98, 200, 33),
                   (0xffffffdf, 33, 8), (0x20000, 65536, 1)]
        cases = [exercise(*case, directory) for case in vectors]
        # Repacketize a sparse image spanning almost the whole address space. A
        # flat conversion here would incorrectly densify the multi-gigabyte hole.
        inputs = [str(ROOT / "examples" / f) for f in ("loader.s19", "upper.s37")]
        invoke(directory, *CLI, *inputs, "--entry", "0x1000", "-o", "sparse.srec")
        invoke(directory, "objcopy", "-I", "srec", "-O", "srec", "--srec-forceS3",
               "--srec-len", "3", "sparse.srec", "repacked.srec")
        invoke(directory, *CLI, *inputs, "--entry", "0x1000", "--compare", "repacked.srec",
               "--report", "check.json")
        audit = json.loads((directory / "check.json").read_text())
        assert audit["comparison"]["match"] and audit["mapped_bytes"] == 9
        return {"objcopy": invoke(directory, "objcopy", "--version").splitlines()[0],
                "bidirectional_cases": cases, "sparse_roundtrip": {
                    "ranges": audit["ranges"], "entry": audit["entry"], "differing_bytes": 0,
                    "gnu_repacketized_records": (directory / "repacked.srec").read_text().splitlines()}}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
