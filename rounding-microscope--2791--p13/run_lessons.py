"""Replay the lesson sheet against the end-user CLI, checking expected words."""
import csv
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
with (root / "examples/lessons.csv").open(encoding="utf-8") as lessons:
    for row in csv.DictReader(lessons):
        args = [row[k] for k in ("arg1","arg2","arg3") if row[k]]
        command = [sys.executable, "-B", str(root / "microscope.py"), "--json",
                   "--mode", row["mode"], row["action"], "--", *args]
        data = json.loads(subprocess.check_output(command))
        result = data["result"] if "result" in data else data["traces"][0]["result"]
        if result["raw"] != int(row["expected"], 16):
            raise AssertionError((row, result))
        print(f"{row['lesson']} | {row['action']} {' '.join(args)} | {result['bits']} | {result['value']}")
