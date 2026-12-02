"""Optional integration check; retrieves frozen public client exports into a temporary directory."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
REV = "b0b8f224725da10d4226cb8aba0aa261c4b6b891"
BASE = f"https://raw.githubusercontent.com/collective/icalendar/{REV}/src/icalendar/tests/calendars/"
SAMPLES = {
    "alarm_google_future.ics": [("2024-10-04T18:00:00Z", "DISPLAY"),
                                ("2024-10-04T18:00:00Z", "EMAIL"),
                                ("2024-10-04T18:01:00Z", "DISPLAY"),
                                ("2024-10-04T18:05:00Z", "DISPLAY")],
    "alarm_etar_future.ics": [("2024-10-05T11:30:00Z", "DISPLAY"),
                              ("2024-10-05T11:35:00Z", "DISPLAY"),
                              ("2024-10-05T11:55:00Z", "DISPLAY")],
    "alarm_thunderbird_future.ics": [("2024-10-23T13:15:00Z", "DISPLAY"),
                                     ("2024-10-23T13:45:00Z", "DISPLAY")],
}


def main():
    with tempfile.TemporaryDirectory() as td:
        for name, expected in SAMPLES.items():
            path = Path(td) / name
            with urlopen(BASE + name, timeout=20) as source:
                raw = source.read()
            path.write_bytes(raw)
            output = Path(td) / "report.json"
            p = subprocess.run([sys.executable, "-B", str(ROOT / "alarm_audit.py"), str(path),
                                str(path), "--format", "json", "-o", str(output), "--check"],
                               capture_output=True, text=True)
            report = json.loads(output.read_bytes())
            assert p.returncode == 0, p.stderr
            rows = report["events"][0]["kept"]
            assert [(row["utc"], row["action"]) for row in rows] == expected
            assert all(row["count"] == 1 for row in rows)
            outcome = str(expected)
            print(name, hashlib.sha256(raw).hexdigest(), outcome)


if __name__ == "__main__":
    main()
