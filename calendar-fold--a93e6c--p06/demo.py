"""Run the documented paths and verify two serialized products in a temporary directory."""
from pathlib import Path
from subprocess import run
import sys
import tempfile


def demo(*args, expected=0):
    result = run([sys.executable, "-B", "calendar_fold.py", *map(str, args)],
                 cwd=Path(__file__).resolve().parent, text=True, capture_output=True)
    print("$ calendar_fold.py", " ".join(map(str, args)))
    print((result.stdout or result.stderr).strip(), "\n")
    if result.returncode != expected:
        raise SystemExit(f"Expected exit {expected}, got {result.returncode}")


if __name__ == "__main__":
    demo("audit", "examples/autumn.json", "--fold", "late", "--issues-only")
    demo("audit", "examples/lord-howe.json", "--view-zone", "Australia/Lord_Howe")
    with tempfile.TemporaryDirectory() as tmp:
        for fmt in ["ics", "csv"]:
            path = Path(tmp) / ("shifts." + fmt)
            demo("export", "examples/autumn.json", path)
            demo("verify", "examples/autumn.json", path)
            demo("verify", "examples/autumn.json", path, "--fold", "late", expected=1)
