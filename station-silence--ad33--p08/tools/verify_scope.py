"""Exercise record-selection boundaries, errors and recovery via the public CLI."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
STATION = "USW00094728"
source = ROOT / "examples/noaa" / (STATION + ".dly")
rows = source.read_bytes().splitlines()
selected = next(r for r in rows if r[11:21] == b"202402PRCP")
other_element = next(r for r in rows if r[11:21] == b"202402TMAX")
other_month = next(r for r in rows if r[11:21] == b"202401PRCP")
other_station = next(r for r in (source.parent / "USW00014732.dly").read_bytes().splitlines()
                     if r[11:21] == b"202402PRCP")

cases = [
    ("selected_duplicate", [selected, selected], 2, "重复"),
    ("other_element_duplicate", [selected, other_element, other_element], 0, ""),
    ("other_month_duplicate", [selected, other_month, other_month], 0, ""),
    ("other_station_duplicate", [selected, other_station, other_station], 0, ""),
    ("bad_numeric_outside_selected_element", [selected,other_element[:21]+b"abcde"+other_element[26:]], 0, ""),
    ("bad_numeric_in_selected_month_outside_day_window", [selected[:21]+b"abcde"+selected[26:]], 2, "数值槽无效"),
    ("bad_length_outside_selected_element", [selected,other_element[:-1]], 2, "269"),
]
results = []
with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
    cwd = Path(tmp)
    for name, records, expected_code, expected_text in cases:
        path = cwd / (name + ".dly")
        out = cwd / ("report-" + name)
        cmd = [sys.executable, "-B", str(ROOT/"station_silence.py"), path.name, "--element","PRCP",
               "--station",STATION,"--start","2024-02-29","--end","2024-02-29",
               "--assume-window","--out",out.name]
        path.write_bytes(b"\r\n".join(records) + b"\r\n")
        result = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
        assert result.returncode == expected_code and expected_text in result.stderr, result
        entry = {"case":name,"exit":result.returncode,"stderr":result.stderr.strip()}
        if expected_code:
            assert not out.exists() and not list(cwd.glob(".station-silence-*"))
            path.write_bytes(selected+b"\n")
            retry = subprocess.run(cmd,cwd=cwd,text=True,capture_output=True)
            assert retry.returncode == 0, retry.stderr
            entry["same_destination_retry_exit"] = retry.returncode
        with (out/"station_summary.csv").open(newline="") as handle:
            row, = csv.DictReader(handle)
        assert row["valid_days"] == "1" and row["gap_days"] == "0"
        entry["final_valid_days"] = int(row["valid_days"])
        results.append(entry)

print(json.dumps(results, ensure_ascii=False, indent=2))
