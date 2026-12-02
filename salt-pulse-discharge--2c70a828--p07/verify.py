"""Exercise public commands and verify the interval arithmetic. Python 3.10+."""
import csv
import io
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAMPLES = ROOT / "samples"


def run(path, cfg, out, expected):
    proc = subprocess.run([sys.executable, "-B", str(ROOT / "saltbook.py"), str(path),
                           str(cfg), "--out", str(out)], text=True, capture_output=True)
    assert proc.returncode == expected, (proc.returncode, proc.stdout, proc.stderr)
    if expected == 1:
        assert "Traceback" not in proc.stderr
        return proc.stderr
    report = json.loads(out.read_text())
    assert json.loads(proc.stdout) == {k: v for k, v in report.items() if k != "ledger"}
    if report["ledger"]:
        area = math.fsum(row["interval_area_mg_s_L"] for row in report["ledger"])
        assert area == report["diagnostics"]["signed_area_mg_s_L"]
    return report


def verify():
    cfg = SAMPLES / "triangle.json"
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        out, trace = root / "audit.json", root / "record.csv"
        control = run(SAMPLES / "triangle.csv", cfg, out, 0)
        assert control["discharge_L_s"] == 10.
        assert [r["interval_area_mg_s_L"] for r in control["ledger"]] == [0., 50., 50.]
        trace.write_text("time_s,ect_uS_cm\n-20,100\n-10,100\n0,100\n10,110\n20,100\n30,100\n40,100\n")
        assert run(trace, cfg, out, 0)["discharge_L_s"] == 10
        wide = root / "wide.json"
        wide.write_text(json.dumps(dict(json.loads(cfg.read_text()), max_gap_s=14)))
        trace.write_text(trace.read_text().replace("10,110", "7,110"))
        irregular = run(trace, wide, out, 0)
        assert [r["interval_area_mg_s_L"] for r in irregular["ledger"]] == [0.,35.,65.]
        assert run(trace, cfg, out, 2)["flags"] == ["sampling_gap"]
        tail = run(SAMPLES / "raised-tail.csv", cfg, out, 2)
        assert "post_background_inconsistent_with_pretrend" in tail["flags"]
        assert tail["discharge_L_s"] is None
        real = SAMPLES / "creek2010/SD_data.csv"
        realcfg = SAMPLES / "creek2010/review.json"
        creek = run(real, realcfg, out, 0)
        assert math.isclose(creek["discharge_L_s"], 11911.64722096, rel_tol=1e-10)
        assert len(creek["ledger"]) == 591
        rows = list(csv.reader(io.StringIO(real.read_text())))
        with trace.open("w", newline="") as f:
            csv.writer(f).writerows(rows[:600])
        cut = run(trace, realcfg, out, 2)
        assert cut["discharge_L_s"] is None and "insufficient_background_readings" in cut["flags"]
        saved = out.read_bytes()
        trace.write_text("time_s,ect_uS_cm\n0,100\n0,101\n")
        assert "strictly increase" in run(trace, cfg, out, 1)
        assert out.read_bytes() == saved
        trace.write_text("time_s,ect_uS_cm\n0,nan\n")
        assert "finite" in run(trace, cfg, out, 1)
        assert out.read_bytes() == saved
        assert "overlaps" in run(real, realcfg, real, 1)
        print("PASS  flat/drifting 10 L/s | irregular 35+65 | gap | raised tail | creek 591 ledger rows")
        print("PASS  real capture cut at 599 s | duplicate time | NaN | previous report and source preserved")


if __name__ == "__main__":
    verify()
