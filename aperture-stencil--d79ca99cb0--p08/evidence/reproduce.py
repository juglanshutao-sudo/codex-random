"""Rebuild the sample edition in a temporary directory and compare all artifacts."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(args, exit_code=0):
    result = subprocess.run([sys.executable, "-B", "stencil.py", *args], cwd=ROOT, capture_output=True, text=True)
    print(result.stdout.strip() or result.stderr.strip())
    if result.returncode != exit_code:
        raise RuntimeError(f"expected exit {exit_code}, got {result.returncode}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "edition"
        build = ["compile", "examples/field.reg", "--width", "28", "--height", "20", "--output", str(dest)]
        run(build)
        run(["probe", str(dest), "14", "10"])
        run(["probe", str(dest), "5", "7"])
        run(build, 2)
        run(["compile", "examples/sky-frame.reg", "--width", "28", "--height", "20", "--output", str(dest.parent / "bad")], 2)
        for name in ["source.reg", "mask.fits", "audit.json"]:
            if (dest / name).read_bytes() != (ROOT / "examples/edition" / name).read_bytes():
                raise RuntimeError(f"reference artifact mismatch: {name}")
            print(f"{name}: byte-identical to versioned example")
