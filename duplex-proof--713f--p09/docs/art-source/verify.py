"""Rebuild the two archived examples in an empty temporary directory."""
from hashlib import sha256
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory


SOURCE = Path(__file__).resolve().parent
ARCHIVE = SOURCE.parents[1] / "examples" / "art"
EXPECTED = {
    "needle.png": "3091b89070676d18dd51de02e3aba893b34c5ab359336e2bdc542a2a7cbe33dc",
    "return.jpg": "3230fe9cc5d287c1fc8dca9f66619d1b9e0c294cbbdb279281f1b00fa0bebc1b",
}


def main():
    with TemporaryDirectory() as temp:
        generated = Path(temp) / "examples" / "art"
        generated.mkdir(parents=True)
        run([sys.executable, str(SOURCE / "generate.py")], cwd=temp, check=True)
        for name, wanted in EXPECTED.items():
            archived = (ARCHIVE / name).read_bytes()
            new = (generated / name).read_bytes()
            if new != archived or sha256(new).hexdigest() != wanted:
                raise SystemExit(f"Mismatch in {name}; check font and encoder versions.")
            print(f"{name}  {len(new)} bytes  {wanted}  byte-identical")


if __name__ == "__main__":
    main()
