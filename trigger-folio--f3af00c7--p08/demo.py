"""Replay the documented export in a disposable directory and reopen both files."""
import csv
import json
from pathlib import Path
import tempfile

from folio import run

base = Path(__file__).resolve().parent / "examples"
with tempfile.TemporaryDirectory() as work:
    out = Path(work) / "window"
    run(base/"relay.cfg", base/"relay.dat", "-.25", ".75", "recorded", out)
    with (out/"waveform.csv").open(newline="") as source:
        print(source.read().rstrip())
    report = json.loads((out/"window.json").read_text())
    print("边沿的相邻观测区间 (ms, 相对触发)")
    for e in report["edges"]:
        print(f"{e['name']}  {e['before']} → {e['after']}   ({e['from_time_ms_exact']}, {e['time_ms_exact']}]")
