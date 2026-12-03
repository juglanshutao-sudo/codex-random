"""Run from the project root; inspect handoff CSVs in a fresh process."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as scratch:
    root = Path(scratch)
    edl = root / "timeline.edl"
    inv = root / "inventory.csv"
    inv.write_text("reel,start,end\nR,00:00:59;26,00:01:00;12\n")
    body = ("FCM: DROP FRAME\n"
            "001 R V C 00:00:59;28 00:01:00;05 01:00:00;00 01:00:00;05\n"
            "002 R V C 00:01:00;04 00:01:00;09 01:05:00;02 01:05:00;07\n")
    def invoke(label, content, expected=None):
        edl.write_text(content)
        dest = root / label
        p = subprocess.run([sys.executable, "-B", "pull.py", edl, inv, "--rate", "29.97df",
                            "--before", "3", "--after", "4", "--out", dest],
                           text=True, capture_output=True)
        print(label, "exit", p.returncode, p.stdout.strip(), p.stderr.strip())
        if expected is not None:
            assert p.returncode == expected
        if not dest.exists():
            return
        def table(name):
            with (dest / name).open(newline="") as stream:
                return list(csv.DictReader(stream))
        pulls, recut, issues = [table(n + ".csv") for n in ("pulls", "recut", "diagnostics")]
        print("pulls", pulls, "recut", [(r["line"], r["status"], r["offset_in"], r["offset_out"]) for r in recut],
              "diagnostics", [(r["line"],r["code"]) for r in issues])
        print("saved summary", json.loads((dest / "summary.json").read_text()))
        return pulls, recut, issues
    pulls, recut, issues = invoke("handoff", body, 0)
    # Independent chronological frame list at the skipped minute.
    tc = ["00:00:59;" + str(n) for n in range(26,30)] + [f"00:01:00;{n:02d}" for n in range(2,13)]
    assert len(pulls) == 1 and pulls[0]["in_tc"] == tc[0] and pulls[0]["out_tc"] == tc[-1]
    for r in recut:
        assert tc[int(r["offset_in"])] == r["src_in_tc"] and tc[int(r["offset_out"])] == r["src_out_tc"]
    invoke("invalid-df", body.replace("00:01:00;04", "00:01:00;00"), 1)
    invoke("motion", body + "M2 R 59.94 00:01:00;04\n", 1)
    invoke("freeze", body + "* * FREEZE FRAME\n")
    invoke("overlap", body.replace("01:05:00;02 01:05:00;07", "01:00:00;03 01:00:00;08"))
    invoke("handoff", body, 2)
