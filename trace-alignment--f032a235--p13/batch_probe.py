"""Measure the complete align/write and read/verify commands on 1,000 synthetic cases."""
import csv
import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter

from model import read_log

if __name__ == "__main__":
    model = "examples/invoice.json"
    template = list(read_log("examples/invoices.csv").values())
    samples = {}
    with tempfile.TemporaryDirectory() as tmp:
        events = Path(tmp) / "batch.csv"
        report = Path(tmp) / "batch.json"
        with events.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["case", "seq", "activity"])
            for case in range(1000):
                writer.writerows((f"case-{case}", seq, label) for seq, label in template[case % len(template)])
        for mode, args in [("align", ["-o", report]), ("verify", [report])]:
            cmd = [sys.executable, "-B", "trace_align.py", mode, model, events, *args]
            durations = []
            for _ in range(3):
                start = perf_counter()
                proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
                durations.append(round(perf_counter() - start, 6))
            samples[mode] = durations
        result = dict(cases=1000, events=sum(len(template[i % 3]) for i in range(1000)),
                      templates=3, wall_seconds=samples, report_bytes=report.stat().st_size,
                      verify_stdout=proc.stdout.strip(),
                      environment=[platform.python_version(), platform.machine(), platform.system()])
    print(json.dumps(result, indent=2))
