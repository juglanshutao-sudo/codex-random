"""Exercise three everyday score-editing mistakes through the public CLI."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
source = json.loads((ROOT / "score.json").read_text())
cases = [
    ("second chapter: typo", 1, 2, "density", "densitty"),
    ("first chapter: density below range", 0, 3, "density", -2),
    ("third chapter: time crossed previous point", 2, 3, "at", 0.09),
]
for label, chapter, point, field, value in cases:
    score = copy.deepcopy(source)
    selected = score["movements"][chapter]["points"][point]
    if isinstance(value, str):
        selected[value] = selected.pop(field)
    else:
        selected[field] = value
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "score.json"
        path.write_text(json.dumps(score))
        out = Path(tmp) / "recording"
        result = subprocess.run([sys.executable, str(ROOT / "render.py"), "--score", str(path),
                                 "--out", str(out)], capture_output=True, text=True)
        assert result.returncode == 2 and not out.exists()
        print(label, "=>", result.stderr.strip())
