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
import zipfile
from datetime import datetime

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


def check_source_records(rows):
    with zipfile.ZipFile(ROOT / REAL[0]) as z:
        with io.TextIOWrapper(z.open("stop_times.txt"), encoding="utf-8-sig") as stream:
            records = list(csv.DictReader(stream))
        for row in rows:
            for side, field in [("arr", "arrival_time"), ("dep", "departure_time")]:
                src = records[int(row[side + "_record"]) - 2]
                assert (src["trip_id"], src["stop_id"], src["stop_sequence"], src[field]) == tuple(
                    row[side + "_" + k] for k in ("trip", "stop", "seq", "time"))
            wait = datetime.fromisoformat(row["dep_utc"]) - datetime.fromisoformat(row["arr_utc"])
            assert wait.total_seconds() == int(row["wait_s"])


def check_linked():
    with tempfile.TemporaryDirectory() as tmp:
        feed = Path(tmp) / "linked"
        shutil.copytree(ROOT / "samples/linked", feed)
        def pair(arr, dep):
            args = [str(feed), *NIGHT[1:], "--from-stop", arr, "--to-stop", dep, "--end", "24:06:00"]
            return next(r for r in run(args)["rows"] if r["arr_trip"] == "IN" and r["dep_trip"] == "NEXT")
        rules = feed / "transfers.txt"
        original = rules.read_text()
        cases = [("A", "B", "short", -120), ("A", "HUB0", "unknown_minimum", None),
                 ("HUB0", "B", "unknown_minimum", None), ("HUB0", "HUB0", "review_linked_trips", None)]
        for typ in ("4", "5"):
            rules.write_text(original.replace(",,4,,", f",,{typ},,"))
            for arr, dep, status, slack in cases:
                r = pair(arr, dep)
                assert (r["status"], r["slack_s"], r["arr_stop"], r["dep_stop"]) == (status, slack, arr, dep)
                assert (r["arr_date"], r["dep_date"]) == ("2025-01-03", "2025-01-04")
                assert (r["arr_terminal_stop"], r["arr_terminal_seq"], r["dep_origin_stop"], r["dep_origin_seq"]) == ("HUB0", 3, "HUB0", 0)
                if status == "review_linked_trips":
                    assert r["rule"] == f"transfers.txt#3/type={typ}" and r["wait_s"] == 60
                    assert (r["arr_record"],r["dep_record"],r["arr_calendar"],r["dep_calendar"]) == (12,13,"calendar.txt#2","calendar_dates.txt#3")
            # Explicit platforms must match the reported pair, too.
            rules.write_text(original.replace(",,4,,", f"HUB0,HUB0,{typ},,"))
            assert pair("HUB0", "HUB0")["status"] == "review_linked_trips"
        # The same stop ID is also visited mid-route; sequence, not just identity, decides.
        times = feed / "stop_times.txt"
        times.write_text(times.read_text().replace("24:04:00,A,2", "24:04:00,HUB0,2"))
        rows = run([str(feed), *NIGHT[1:], "--from-stop", "HUB0", "--to-stop", "HUB0", "--end", "24:06:00"])["rows"]
        assert [(r["arr_seq"],r["status"]) for r in rows if r["dep_trip"] == "NEXT"] == [(2,"unknown_minimum"),(3,"review_linked_trips")]
        # Represent the identical midnight transition entirely on Friday's service.
        trips = feed / "trips.txt"
        trips.write_text(trips.read_text().replace("G,ADD,NEXT", "G,FRI,NEXT"))
        tt = times.read_text().splitlines()
        times.write_text("\n".join(r.replace("00:", "24:", 1).replace(",00:", ",24:", 1)
                                   if r.startswith("NEXT,") else r for r in tt) + "\n")
        rows = run([str(feed), *NIGHT[1:], "--from-stop", "HUB0", "--to-stop", "HUB0", "--end", "24:06:00"])["rows"]
        full = next(r for r in rows if r["arr_seq"] == 3 and r["dep_trip"] == "NEXT")
        assert full["arr_date"] == full["dep_date"] == "2025-01-03"
        assert full["wait_s"] == 60 and full["status"] == "review_linked_trips"
    print("OK linked types 4/5: full, both partial, either partial, explicit platforms, repeated stop, same and different service dates")


def main():
    assert hashlib.sha256((ROOT / REAL[0]).read_bytes()).hexdigest() == "ff39d3763a105ae9cdb7a819d3c3350195d2e34ee95e322652e516a1d3d037cc"
    ledger = run(REAL, "csv")
    assert ledger == (ROOT / "evidence/v3-cairns.csv").read_text()
    assert [int(r["slack_s"]) for r in csv.DictReader(io.StringIO(ledger))] == [-240,-300,-120,300,-300,-120,300]
    check_source_records(list(csv.DictReader(io.StringIO(ledger))))
    print("OK all 14 source records and 7 UTC differences directly match the original archive")
    print("OK Cairns archive SHA-256, 3 arrivals, 7 candidates, 5 short / 2 sufficient")
    holiday = REAL.copy()
    holiday[2] = "2014-06-09"
    holiday_report = run(holiday)
    assert holiday_report == json.loads((ROOT / "evidence/v3-holiday.json").read_text())
    assert holiday_report["arrivals"] == 1 and holiday_report["rows"][0]["wait_s"] == 540
    assert "Sunday" in holiday_report["rows"][0]["arr_service"]
    assert {r["status"] for r in run(REAL[:-2])["rows"]} == {"unknown_minimum"}
    assert "750245" in run([*REAL, "--to-stop", "missing750245"], fail=True)
    print("OK real holiday exceptions, unlisted thresholds, unknown stop error")
    output = run(NIGHT)
    assert output == json.loads((ROOT / "evidence/v3-night.json").read_text())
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
    check_linked()


if __name__ == "__main__":
    main()
