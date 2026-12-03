"""Exercise public commands and verify the interval arithmetic. Python 3.10+."""
import csv
import hashlib
import io
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAMPLES = ROOT / "samples"


def run(path, cfg, out, expected, *extra):
    proc = subprocess.run([sys.executable, "-B", str(ROOT / "saltbook.py"), str(path),
                           str(cfg), "--out", str(out), *extra], text=True, capture_output=True)
    assert proc.returncode == expected, (proc.returncode, proc.stdout, proc.stderr)
    if expected == 1:
        assert "Traceback" not in proc.stderr
        return proc.stderr
    report = json.loads(out.read_text())
    assert json.loads(proc.stdout) == {k: v for k, v in report.items() if k not in ("ledger", "background_ledger")}
    if report["ledger"]:
        area = math.fsum(row["interval_area_mg_s_L"] for row in report["ledger"])
        assert area == report["diagnostics"]["signed_area_mg_s_L"]
    return report


def verify_window_edges(root):
    controls = SAMPLES / "window-edge"
    cfg = controls / "review.json"
    out = root / "edge.json"
    full = run(controls / "full.csv", cfg, out, 0)
    assert full["discharge_L_s"] == 1500/44
    assert [r["interval_area_mg_s_L"] for r in full["ledger"]] == [0.,8.,21.,15.]
    assert full["diagnostics"]["max_observed_gap_s"] == 5
    cut = run(controls / "hole.csv", cfg, out, 2)
    assert cut["flags"] == ["sampling_gap"] and cut["discharge_L_s"] is None
    qc = cut["diagnostics"]["coverage"]
    assert qc["post_background"]["longest_interval"] == dict(
        endpoints_s=[21,60], duration_s=39, overlap_s=19)
    assert qc["integrated_event"]["longest_interval"]["duration_s"] == 4
    edge = root / "edge.csv"
    rows = (controls / "full.csv").read_text().splitlines()
    # Keep two points in the front window, with a 30 s interval across its left edge.
    edge.write_text("\n".join([rows[0], "-25,100", *rows[2:]])+"\n")
    left = run(edge, cfg, out, 2)
    assert left["flags"] == ["sampling_gap"]
    assert left["diagnostics"]["coverage"]["pre_background"]["longest_interval"] == dict(
        endpoints_s=[-25,5], duration_s=30, overlap_s=5)
    # An interval ending exactly at the edge has zero overlap with the request.
    edge.write_text("\n".join([rows[0], "-90,100", *rows[1:], "140,100"])+"\n")
    assert run(edge, cfg, out, 0)["diagnostics"]["max_observed_gap_s"] == 5
    # Capture stops before the window. Preserve coverage diagnostics despite no tail points.
    edge.write_text("\n".join(rows[:6])+"\n")
    missing = run(edge, cfg, out, 2)
    q = missing["diagnostics"]["coverage"]["post_background"]
    assert q["outside_record_s"] == 20 and q["longest_interval"] is None
    print("PASS  complete edge threshold 5s | right 39s/19s overlap | left 30s/5s overlap | exterior touch | missing tail")


def verify():
    cfg = SAMPLES / "triangle.json"
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        verify_window_edges(root)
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
        variants = SAMPLES / "creek2010/scenarios.json"
        review = run(real, realcfg, out, 0, "--scenarios", str(variants))
        ledger = review["background_ledger"]
        assert len(ledger) == 261
        assert sum(row["phase"] == "pre" for row in ledger) == 150
        assert max(abs(row["pretrend_residual_uS_cm"]) for row in ledger if row["phase"] == "post") == 1
        assert review["sha256"]["scenarios"] == hashlib.sha256(variants.read_bytes()).hexdigest()
        cases = {row["name"]:row for row in review["scenarios"]}
        assert math.isclose(cases["mass-comment"]["discharge_L_s"], review["discharge_L_s"] / 100, rel_tol=1e-14)
        assert math.isclose(cases["calibration-table"]["discharge_L_s"], 10734.30258052)
        assert math.isclose(cases["later-background"]["discharge_L_s"], 11909.07325209)
        assert cases["early-background"]["change_from_base_percent"] is None
        assert cases["early-background"]["flags"] == ["post_background_inconsistent_with_pretrend"]
        # Extract the changed settings and reproduce a withheld variant via the normal public entry.
        varied_cfg = root / "varied.json"
        varied_cfg.write_text(json.dumps(cases["early-background"]["settings"]))
        early = run(real, varied_cfg, out, 2)
        assert early["diagnostics"]["signed_area_mg_s_L"] == cases["early-background"]["signed_area_mg_s_L"]
        # A valid scenario can restore a complete capture when the base review is incomplete.
        restore = root / "restore.json"
        restore.write_text(json.dumps([dict(name="restore", reason="restore late quiet window", changes={"post_s":[740,850]})]))
        restored = run(real, varied_cfg, out, 2, "--scenarios", str(restore))
        assert restored["scenarios"][0]["discharge_L_s"] == review["discharge_L_s"]
        assert restored["scenarios"][0]["change_from_base_percent"] is None
        keep = out.read_bytes()
        restore.write_text('[{"name":"invalid","reason":"missing source","changes":{"mass_mg":999}}]')
        assert "mass_source" in run(real, realcfg, out, 1, "--scenarios", str(restore))
        assert out.read_bytes() == keep
        print("PASS  261 flank ledger rows | four creek scenarios | replay variant | withheld base | invalid scenario preserves output")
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
