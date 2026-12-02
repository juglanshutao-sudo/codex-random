"""Run the public CLI on the included patterns without writing into the checkout."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def cli(*args):
    command = [sys.executable, "-B", str(ROOT / "orbit.py"), *map(str, args)]
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def main():
    for name in ("empty", "single", "block-and-speck", "blinker", "ten-cell-line", "lwss", "glider"):
        print(f"{name:<16} {cli('classify', 'examples/' + name + '.rle')}")
    for flag, limit in (("--generations", 3), ("--history", 19), ("--cells", 4)):
        print(f"{flag:<16} {cli('classify', 'examples/glider.rle', flag, limit)}")
    with tempfile.TemporaryDirectory() as tmp:
        seed = "examples/glider.rle"
        certificate = Path(tmp, "glider.json")
        certificate.write_text(cli("classify", seed, "--json") + "\n", encoding="utf-8")
        print(cli("verify", seed, certificate))
        for target in (2, 4, 10**18):
            print(cli("sample", seed, certificate, target))


if __name__ == "__main__":
    main()
