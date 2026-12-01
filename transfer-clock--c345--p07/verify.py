"""Re-run the CLI offline, including two independently calculated stop-pair ledgers."""
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
REAL = ["samples/cairns-2014.zip", "--date", "2014-06-02", "--from-stop", "750245", "--to-stop",
        "750246", "--start", "08:00:00", "--end", "08:20:00", "--window", "600", "--assume-min", "300"]
NIGHT = ["samples/night", "--date", "2025-01-03", "--from-stop", "A", "--to-stop",
         "B", "--start", "24:00:00", "--end", "24:05:00", "--window", "300"]


def run(args, fmt="json", fail=False):
    p = subprocess.run([sys.executable, "audit.py", *args, "--format", fmt], cwd=ROOT,
                       capture_output=True, text=True)
    if fail:
        assert p.returncode == 2 and "Traceback" not in p.stderr, p
        return p.stderr
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout) if fmt == "json" else p.stdout


def main():
    assert hashlib.sha256((ROOT / REAL[0]).read_bytes()).hexdigest() == "ff39d3763a105ae9cdb7a819d3c3350195d2e34ee95e322652e516a1d3d037cc"
    ledger = run(REAL, "csv")
    assert ledger == (ROOT / "evidence/cairns.csv").read_text()
    assert [int(r["slack_s"]) for r in csv.DictReader(io.StringIO(ledger))] == [-240,-300,-120,300,-300,-120,300]
    print("OK Cairns archive SHA-256, 3 arrivals, 7 candidates, 5 short / 2 sufficient")
    holiday = REAL.copy()
    holiday[2] = "2014-06-09"
    holiday_report = run(holiday)
    assert holiday_report == json.loads((ROOT / "evidence/holiday.json").read_text())
    assert holiday_report["arrivals"] == 1 and holiday_report["rows"][0]["wait_s"] == 540
    assert "Sunday" in holiday_report["rows"][0]["arr_service"]
    assert {r["status"] for r in run(REAL[:-2])["rows"]} == {"unknown_minimum"}
    assert "750245" in run([*REAL, "--to-stop", "missing750245"], fail=True)
    print("OK real holiday exceptions, unlisted thresholds, unknown stop error")
    output = run(NIGHT)
    assert output == json.loads((ROOT / "evidence/night.json").read_text())
    assert [(r["dep_trip"],r["dep_date"],r["wait_s"],r["slack_s"],r["status"]) for r in output["rows"]] == [
        ("NEXT","2025-01-04",180,60,"sufficient"), ("LATE","2025-01-03",240,-60,"short"),
        ("BLOCK","2025-01-04",300,None,"forbidden")]
    assert run([*NIGHT,"--window","179"])["rows"][0]["status"] == "no_departure"
    print("OK 24:04 to 00:07, calendar add/remove, inclusive horizon, trip/route/station priority")
    with tempfile.TemporaryDirectory() as tmp:
        feed = Path(tmp) / "night"
        shutil.copytree(ROOT / NIGHT[0], feed)
        args = [str(feed), *NIGHT[1:]]
        with (feed/"transfers.txt").open("a") as f:
            f.write("A,B,0,,IN,NEXT,,\n")
        conflict = run(args)["rows"][0]
        assert conflict["status"] == "ambiguous" and conflict["slack_s"] is None
        with (feed/"frequencies.txt").open("w") as f:
            f.write("trip_id,start_time,end_time,headway_secs\nNEXT,00:07:00,01:00:00,600\n")
        out = run(args)
        assert out["excluded_stop_time_records_feedwide"] == {"dep_frequency": 1}
        assert [r["dep_trip"] for r in out["rows"]] == ["LATE","BLOCK"]
        (feed/"calendar.txt").unlink()
        assert run(args)["arrivals"] == 0
    print("OK equal specificity conflict, frequency template exclusion, calendar_dates-only input")


if __name__ == "__main__":
    main()
