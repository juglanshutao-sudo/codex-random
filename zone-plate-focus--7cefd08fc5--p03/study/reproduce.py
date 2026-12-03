"""Run from any cwd, compare V1 with independent quadrature, and write raw evidence."""
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "v0"))
from quadrature import field

def compute(settings):
    out = subprocess.run(["node", str(ROOT / "cli.mjs"), "-"], check=True,
                         input=json.dumps(settings), capture_output=True, text=True)
    return json.loads(out.stdout)

def reproduce(dest):
    dest.mkdir(parents=True, exist_ok=True)
    base = json.loads((ROOT / "examples/odd16.json").read_text())
    cases = {
        "odd16": {}, "removed5":{"mask": "1010001010101010"},
        "transparent":{"mask":"1"*16}, "opaque":{"mask":"0"*16},
        "detuned":{"probeNm":665}, "restored":{"probeNm":665, "probeMm":80},
        "coarse":{"mask":"10"*32,"startMm":90,"endMm":110,"points":4},
        "resolved":{"mask":"10"*32,"startMm":90,"endMm":110,"points":401},
        "high_angle":{"startMm":0.5,"endMm":2,"points":5},
        "edge":{"startMm":97,"endMm":99,"points":17}
    }
    summary = {}
    with (dest/"scans.csv").open("w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["case","z_mm","field_real","field_imag","intensity_over_incident"])
        for name, updates in cases.items():
            r = compute(base | updates)
            for p in r["samples"]:
                w.writerow([name, p["zMm"], p["real"], p["imag"], p["intensity"]])
            summary[name] = {"inputs":r["settings"], "probe":r["probe"]["intensity"],
                             "sample_max":r["max"], "maxima_mm":[p["zMm"] for p in r["brightest"]],
                             "alignment_mm":r["reference"]["zMm"], "flat":r["flat"],
                             "step_rad":r["maxStepPhaseRad"],"phase_error_rad":r["edgePhaseErrorRad"]}
    errors = []
    with (dest/"quadrature.csv").open("w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["mask","probe_nm","z_mm","closed_re","closed_im","midpoint_re","midpoint_im","max_abs_component_error"])
        for z in [72,97,131]:
            s = base | {"mask":"1101001000101001","probeNm":589,"probeMm":z}
            r = compute(s)["probe"]
            ref = field(s["mask"],532,589,100,z,4096)
            err = max(abs(ref.real-r["real"]),abs(ref.imag-r["imag"]))
            errors.append(err)
            w.writerow([s["mask"],589,z,r["real"],r["imag"],ref.real,ref.imag,err])
    assert abs(summary["odd16"]["probe"]-256) <= 1e-9
    assert abs(summary["removed5"]["probe"]-196) <= 1e-9
    assert summary["transparent"]["probe"] < 1e-20
    assert summary["opaque"]["probe"] == 0 and summary["opaque"]["flat"]
    assert summary["detuned"]["probe"] < 30 and summary["restored"]["alignment_mm"] == 80
    assert abs(summary["restored"]["probe"]-256) <= 1e-9
    assert max(errors) <= 2e-6
    assert summary["coarse"]["sample_max"] < 0.25*4096
    assert abs(summary["resolved"]["sample_max"]-4096) < 1e-8
    assert summary["coarse"]["step_rad"] > 1.57 and summary["resolved"]["step_rad"] < 1.57
    assert summary["edge"]["maxima_mm"] == [99]
    assert summary["high_angle"]["phase_error_rad"] > 1
    (dest/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(f"{len(cases)} scans, 3 quadratures, max component error {max(errors):.3g}; all thresholds passed")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python study/reproduce.py OUTPUT_DIRECTORY")
    reproduce(Path(sys.argv[1]))
