"""Emit reproducible per-archive comparison using identical inputs and thresholds."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = ["year","tolerance_s","strategy","matched","unique_bulk","total_abs_offset_s",
           "within","exceeds","incomplete","Hm0_MAE_m","DPD_MAE_s","Tm02_MAE_s","multiple_optimal_sets"]


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(COLUMNS)
    with tempfile.TemporaryDirectory() as work:
        for year, tolerance in [(2005,0),(2023,0),(2023,1200),(2023,2400)]:
            for strategy in ["nearest","ordered"]:
                out = Path(work)/f"{year}-{tolerance}-{strategy}"
                subprocess.run([sys.executable, str(ROOT/"spectrum.py"), "--strategy", strategy,
                                "--spectra",str(ROOT/"data"/f"ndbc_46042_{year}_spectra.csv"),
                                "--bulk",str(ROOT/"data"/f"ndbc_46042_{year}_stdmet.csv"),
                                "--time-seconds",str(tolerance),"--out",str(out)],
                               stdout=subprocess.DEVNULL,check=True)
                with (out/"observations.csv").open() as f:
                    matched = [r for r in csv.DictReader(f) if r["bulk_utc"]]
                summary = json.loads((out/"summary.json").read_text())
                writer.writerow([year,tolerance,strategy,len(matched),len({r["bulk_utc"] for r in matched}),
                                 sum(abs(float(r["bulk_minus_spectrum_s"])) for r in matched),
                                 *[summary["counts"][k] for k in ["within","exceeds","incomplete"]],
                                 *[summary["residuals"][k]["mae"] for k in ["dH_m","dTp_s","dTm02_s"]],
                                 summary.get("station_assignments",{}).get("46042",{}).get("multiple_optimal_pair_sets","")])


if __name__ == "__main__":
    main()
