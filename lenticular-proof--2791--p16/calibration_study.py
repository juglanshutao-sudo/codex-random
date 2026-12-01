"""Run six useful chart sizes/steps and one deliberately unresolved setup."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def main():
    plan = json.loads((ROOT / "demo/shoal.json").read_text())
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        settings = [(span, step) for step in ("0.1", "0.01") for span in (50, 127, 250)]
        settings.append((127, "0.000000001"))
        print("span_mm,step_lpi,sample_length_px,min_adjacent_different_px,max_adjacent_different_px")
        for i, (span, step) in enumerate(settings):
            plan["calibration"].update(span_mm=span, step=step, side=3)
            path = directory / "chart.json"
            path.write_text(json.dumps(plan))
            output = directory / str(i)
            result = subprocess.run([sys.executable, "-B", str(ROOT / "proof.py"), "chart",
                                     str(path), str(output)], capture_output=True, text=True)
            if step == "0.000000001":
                if result.returncode != 2 or "1 distinct" not in result.stderr or output.exists():
                    raise RuntimeError("unresolved group did not block export")
                print(f"{span},{step},3000,rejected,all seven candidates identical")
                continue
            if result.returncode:
                raise RuntimeError(result.stderr)
            report = json.loads((output / "pitch-chart.json").read_text())
            differences = [b["different_from_previous_px"] for b in report["bands"][1:]]
            print(f"{span},{step},{report['scan_length_px']},{min(differences)},{max(differences)}")


if __name__ == "__main__":
    main()
