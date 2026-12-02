"""Run a copy-safe round trip and compare the rebuilt bundle, byte by byte."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CLI = HERE.parent / "salvage.py"


def command(*args, rc=0):
    result = subprocess.run([sys.executable, str(CLI), *map(str, args)], capture_output=True, text=True)
    print(result.stdout.strip() or result.stderr.strip())
    if result.returncode != rc:
        raise RuntimeError(f"unexpected exit code {result.returncode}")


def run():
    source = HERE / "field-notes.txt"
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        archive, repaired, restored = [base / name for name in ("archive", "rebuilt", "restored")]
        command("encode", source, archive, "-k", 3, "-m", 2)
        originals = {p.name: p.read_bytes() for p in archive.iterdir()}
        (archive / "shard-000.bin").unlink()
        parity = archive / "shard-004.bin"
        bad = bytearray(parity.read_bytes())
        bad[0] ^= 1
        parity.write_bytes(bad)
        command("inspect", archive)
        command("recover", archive, restored)
        assert restored.read_bytes() == source.read_bytes()
        command("repair", archive, repaired)
        assert originals == {p.name: p.read_bytes() for p in repaired.iterdir()}
        print("Recovered payload and rebuilt bundle match original bytes.")
        (archive / "shard-002.bin").unlink()
        command("recover", archive, base / "failed", rc=2)
        assert not (base / "failed").exists()
        print("Beyond tolerance: no output path appeared.")


if __name__ == "__main__":
    run()
