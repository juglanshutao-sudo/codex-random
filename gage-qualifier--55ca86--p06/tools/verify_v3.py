"""Export, close, reopen and reproduce series-specific coverage and DST boundaries."""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ICE = ["USGS-13306370","001a62db639c455cacfdff8202e1e88f","00060","00011"]
DAY = "data/salmon-20240120.geojson"
EMPTY = "data/SYNTHETIC-empty.geojson"
SCHED = ["--minutes","240","--anchor","2024-01-19T08:15:00Z","--schedule-evidence",
         "Observed spacing on six published readings in salmon-20240119.geojson; checked on separate 2024-01-20 query.",
         "--zone","America/Boise","--start","2024-01-20T07:00:00Z","--end","2024-01-21T07:00:00Z","--expect-series",*ICE]


def check(out):
    def export(tag, source, *args):
        receipt, dest = out / (tag+".receipt.json"), out / (tag+".csv")
        cmd = [sys.executable,"gage.py","coverage",source,*args,"--receipt",str(receipt)]
        with dest.open("wb") as f:
            proc = subprocess.run(cmd,stdout=f,stderr=subprocess.PIPE,cwd=ROOT)
        assert proc.returncode == 0, proc.stderr
        with dest.open(newline="") as f:
            rows = list(csv.DictReader(f))
        decoded = json.loads(receipt.read_text())
        repeat = subprocess.run([sys.executable,"tools/replay_receipt.py",str(receipt),source],cwd=ROOT,capture_output=True)
        assert repeat.returncode == 0, repeat.stderr
        assert repeat.stdout == dest.read_bytes() and decoded["data_rows"] == len(rows)
        print(tag, len(rows), decoded["csv_sha256"])
        return rows

    out.mkdir(parents=True,exist_ok=True)
    # Learn only from Jan 19. Freeze its phase/period before evaluating Jan 20.
    training = json.loads((ROOT/"data/salmon-20240119.geojson").read_text())["features"]
    stamps = [datetime.fromisoformat(f["properties"]["time"]) for f in training]
    assert len(stamps)==6 and all(b-a == timedelta(hours=4) for a,b in zip(stamps,stamps[1:]))
    for name, field in [("id",ICE[1]),("monitoring_location_id",ICE[0]),("parameter_code","00060"),("statistic_id","00011")]:
        assert json.loads((ROOT/"evidence/v3/salmon-series-metadata.geojson").read_text())["properties"][name] == field
    held, = export("salmon-qualified",DAY,*SCHED,"--approval","Approved","--qualifier","ICE","--qualifier","ESTIMATED")
    assert (held["present"],held["qualifying"],held["window_slots"],held["missing"]) == ("6","6","6","0")
    rejected, = export("salmon-other-approval",DAY,*SCHED,"--approval","Provisional")
    assert (rejected["present"],rejected["excluded_by_filter"],rejected["missing"]) == ("6","6","0")
    missing, = export("empty-declared",EMPTY,*SCHED)
    assert (missing["present"],missing["missing"],missing["window_slots"]) == ("0","6","6")
    missing_slots = export("empty-slots",EMPTY,*SCHED,"--report","slots")
    assert len(missing_slots)==6 and all(row["state"]=="missing" and not row["source_row"] for row in missing_slots)
    # A second expected series sharing the same site and parameter is absent,
    # although real readings exist for the first. The second identity is a test construction.
    real, absent = sorted(export("synthetic-second-identity",DAY,*SCHED,"--expect-series",ICE[0],"synthetic-none",*ICE[2:]),key=lambda r:r["time_series_id"])
    assert (real["present"],absent["present"],absent["missing"]) == ("6","0","6")
    assert "excluded by source" in subprocess.run([sys.executable,"gage.py","coverage",DAY,*SCHED,
        "--expect-series","USGS-outside","other","00060","00011"],cwd=ROOT,capture_output=True,text=True).stderr
    fold = export("potomac-fall-slots","data/fall-window.geojson","--minutes","15","--zone","America/New_York",
                  "--start","2024-11-03T04:00:00Z","--end","2024-11-03T09:00:01Z","--report","slots")
    repeated = [row for row in fold if row["local"][11:13]=="01"]
    assert len(repeated)==8 and [r["fold"] for r in repeated]==["0"]*4+["1"]*4
    with tempfile.TemporaryDirectory() as tmp:
        no_rows=Path(tmp)/"empty.geojson"
        no_rows.write_text('{"type":"FeatureCollection","features":[]}')
        # An absolute seven-minute schedule spans two UTC local dates; local reset would give :00.
        cross=export_temp(ROOT,tmp,no_rows,["--minutes","7","--anchor","2024-04-01T23:59:00Z",
                          "--zone","UTC","--start","2024-04-01T23:57:00Z","--end","2024-04-02T00:20:00Z"])
        assert [r["utc"][11:16] for r in cross]==["23:59","00:06","00:13"]
        print("absolute 7-minute cadence across midnight:",[r["utc"] for r in cross])
        half=export_temp(ROOT,tmp,no_rows,["--minutes","15","--zone","Australia/Lord_Howe",
                         "--start","2024-04-06T13:00:00Z","--end","2024-04-07T13:30:00Z"])
        assert len(half)==98 and sum(int(r["fold"]) for r in half)==2
        print("Lord Howe 24.5-hour day:",len(half),"quarter-hour opportunities, two fold=1 slots")
        # Rename a source after delivery; its byte hash and original receipt filename suffice.
        renamed=Path(tmp)/"renamed.data"
        renamed.write_bytes((ROOT/DAY).read_bytes())
        receipt=out/"salmon-qualified.receipt.json"
        r=subprocess.run([sys.executable,"tools/replay_receipt.py",str(receipt),str(renamed)],cwd=ROOT,capture_output=True)
        assert r.returncode==0,r.stderr
        renamed.write_bytes(renamed.read_bytes()+b" ")
        r=subprocess.run([sys.executable,"tools/replay_receipt.py",str(receipt),str(renamed)],cwd=ROOT,capture_output=True)
        assert r.returncode==2 and b"source SHA-256 mismatch" in r.stderr
        print("renamed original verified; altered source rejected")


def export_temp(root, tmp, source, options):
    dest=Path(tmp)/"grid.csv"
    with dest.open("wb") as f:
        r=subprocess.run([sys.executable,"gage.py","coverage",str(source),*options,"--report","slots","--expect-series",*ICE],
                         cwd=root,stdout=f,stderr=subprocess.PIPE)
    assert r.returncode==0,r.stderr
    with dest.open(newline="") as f: return list(csv.DictReader(f))


if __name__ == "__main__":
    if len(sys.argv)>1:
        check(Path(sys.argv[1]).resolve())
    else:
        with tempfile.TemporaryDirectory() as out: check(Path(out))
