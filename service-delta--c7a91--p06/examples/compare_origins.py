"""Show the effect of relocating one departure using the included Harbour fixture."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
original = root / "examples/before"
with TemporaryDirectory() as tmp:
    work = Path(tmp)
    shifted = work / "shifted"
    shutil.copytree(original, shifted)
    file = shifted / "stop_times.txt"
    file.write_text(file.read_text().replace("07:30:00,Q,2", "07:30:00,W,2"))
    for mode in ("route", "origin"):
        dest = work / mode
        args = [sys.executable, str(root / "service_delta.py"), str(original), str(shifted),
                "--start", "2026-12-24", "--end", "2026-12-24", "--out", str(dest)]
        if mode == "origin":
            args.append("--by-origin")
        subprocess.run(args, check=True, capture_output=True)
        report = json.loads((dest / "report.json").read_text())
        print(json.dumps({"scope": report["scope"], "changes": report["changes"]}, ensure_ascii=False))
