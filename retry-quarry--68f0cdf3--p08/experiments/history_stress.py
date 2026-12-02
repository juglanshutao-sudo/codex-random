"""Generate a known 24-run matrix and exercise the CLI in its own process (Linux)."""
import json
from pathlib import Path
import platform
import resource
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
RUNS = 24
PER_KIND = 200


def sample(kind, run, name):
    if kind == "absent" and run % 3 == 0:
        return ""
    tag = '<testcase classname="Matrix" name="' + name + '">'
    failure = '<failure message="sample assertion"/>'
    markers = {"stable": "", "flip": failure if run % 2 else "",
               "broken": failure, "absent": "", "skipped": "<skipped/>", "collision": ""}
    row = tag + markers[kind] + "</testcase>"
    return row * (2 if kind == "collision" else 1)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        runs = []
        for run in range(RUNS):
            filename = f"ci-{run:02}.xml"
            (folder / filename).write_text("<testsuite>" + "".join(
                sample(kind, run, f"{kind}-{i:03}") for i in range(PER_KIND)
                for kind in ("stable", "flip", "broken", "absent", "skipped", "collision")) + "</testsuite>")
            runs.append({"id": str(run), "reports": [{"scope": "sample", "path": filename}]})
        manifest = folder / "history.json"
        manifest.write_text(json.dumps({"runs": runs}))
        report = folder / "report.json"
        start = time.monotonic()
        cmd = [sys.executable, "-B", str(ROOT / "quarry.py"), str(manifest), "--json", str(report),
               "--limit", f"flaky={PER_KIND}"]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, check=True)
        elapsed = time.monotonic() - start
        peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        data = json.loads(report.read_bytes())
        expected = {"flaky": PER_KIND, "persistent": PER_KIND, "missing": PER_KIND,
                    "ambiguous": PER_KIND, "skipped": PER_KIND, "single-failure": 0}
        assert len(data["tests"]) == 6 * PER_KIND and data["counts"] == expected
        assert len(data["run_order"]) == RUNS and data["gate"]["violations"] == []
        cells = [cell for test in data["tests"] for cell in test["runs"].values()]
        assert len(cells) == RUNS * PER_KIND * 6
        raw_records = sum(len(cell["records"]) for cell in cells)
        assert raw_records == RUNS * PER_KIND * 7 - (RUNS // 3) * PER_KIND
        print(json.dumps({"python": platform.python_version(), "system": platform.system(),
                          "runs":RUNS, "identities":len(data["tests"]), "records":raw_records,
                          "gate_exit":0, "cells_checked":len(cells), "json_bytes":report.stat().st_size,
                          "cli_seconds":round(elapsed,3), "cli_peak_rss_KiB":peak,
                          "observed_counts":data["counts"]}, indent=2))


if __name__ == "__main__":
    main()
