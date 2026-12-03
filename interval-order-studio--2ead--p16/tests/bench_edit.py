"""Measure the actual edit CLI in a fresh process per case (Linux)."""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as folder:
    source = Path(folder) / "chain.json"
    output = Path(folder) / "edit.json"
    for n in (200, 400, 800, 1200):
        names = list(map(str, range(n)))
        source.write_text(json.dumps({"events": names, "edges": list(zip(names, names[1:]))}))
        for case, action, a, b in [("unchanged", "add", "0", "1"), ("redundant", "add", "0", names[-1]),
                                  ("removed", "remove", "0", "1")]:
            start = time.perf_counter()
            with output.open("w") as stream:
                proc = subprocess.Popen([sys.executable, "-B", str(ROOT / "studio.py"), "edit", str(source),
                                         action, a, b], stdout=stream)
                _, status, usage = os.wait4(proc.pid, 0)
                proc.returncode = os.waitstatus_to_exitcode(status)
            elapsed = time.perf_counter() - start
            if proc.returncode:
                raise RuntimeError(f"process exited {proc.returncode}")
            data = json.loads(output.read_text())
            changed = len(data["reachability_added"]) + len(data["reachability_removed"])
            assert changed == (n - 1 if case == "removed" else 0)
            print(json.dumps({"events": n, "case": case, "changed_relations": changed,
                              "peak_rss_kib": usage.ru_maxrss, "seconds": round(elapsed, 4)}), flush=True)
