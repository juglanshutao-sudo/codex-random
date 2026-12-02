"""Run controlled alternatives through the same public inspection CLI as the work order."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
job = json.loads((ROOT / "examples/pinion.json").read_text())
with TemporaryDirectory() as tmp:
    temp = Path(tmp) / "drawing.json"
    for name, prior in [("absent", None), ("bounded", [0, .2]), ("fixed", [.1, .1])]:
        temp.write_text(json.dumps(dict(job, inverse_thinning_mm=prior)))
        cmd = [sys.executable, "-B", str(ROOT / "span_micrometer.py"), "inspect",
               str(temp), str(ROOT / "examples/readings.csv"), "--json"]
        result = json.loads(subprocess.check_output(cmd))
        inv = result["inverse"]
        print(f"{name:8s} thinning={prior!s:12s} common q={inv['common_offset_mm']} mm "
              f"status={inv['status']} x={inv['x_interval']}")
        if prior is None:
            assert inv["x_interval"] is None
        else:
            assert inv["x_interval"][0] < .25 < inv["x_interval"][1]
        print(f"  Apparent zero-thinning x at mean: {inv['x_at_zero_thinning']:.8f}.")
