"""Reproduce source completeness, scope intersection and receipt round trips."""
import csv
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZONE = ["--zone", "America/New_York"]
FALL = "data/fall-window.geojson"
DAY = "data/fall-day.geojson"
RANGE = ["--start", "2024-11-03T04:00:00Z", "--end", "2024-11-03T09:00:01Z"]


def call(*args, fail=False):
    proc = subprocess.run([sys.executable, "gage.py", *args, *ZONE], cwd=ROOT, capture_output=True, text=True)
    assert proc.returncode == (2 if fail else 0), proc.stderr
    if fail:
        assert not proc.stdout
    return proc


def rows(result):
    return list(csv.DictReader(io.StringIO(result.stdout)))


def main():
    print("full vs short", len(rows(call("diff",DAY,FALL))),"changes")
    assert rows(call("diff",DAY,FALL)) == []
    assert len(rows(call("diff",DAY,FALL,"--show-unchanged"))) == 21
    error = call("diff",FALL,"data/spring-day.geojson",fail=True)
    assert "do not overlap" in error.stderr
    print("disjoint source windows:", error.stderr.strip())
    assert "filters differ" in call("diff",FALL,"data/ice.geojson",fail=True).stderr
    full = rows(call("coverage",FALL,"--minutes","15","--start",RANGE[1],"--end","2024-11-04T05:00:00Z"))[0]
    print("requested full day from short snapshot:", [(k,full[k]) for k in ("day_slots","outside_query","present","missing")])
    assert (full["outside_query"],full["present"],full["missing"]) == ("79","21","0")
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp)/"modified.geojson"
        base = json.loads((ROOT/FALL).read_text())
        tail = base["features"][-1:]
        for fields in [{"links":[{"rel":"prev","href":"prev"}]}, {"numberMatched":21},
                       {"numberReturned":0},{"numberReturned":True},{"numberMatched":"21"},
                       {"numberMatched":-1},{"links":None},{"links":["next"]},
                       {"links":[{"rel":2,"href":"/"}]},
                       {"links":[{"rel":"self","href":"https://example.org/?cursor=abc"}]}]:
            doc = dict(type="FeatureCollection",features=tail,**fields)
            source.write_text(json.dumps(doc))
            for verb in [("diff",FALL,str(source)), ("coverage",str(source),"--minutes","15",*RANGE)]:
                call(*verb,fail=True)
        print("rejected ten incomplete or malformed variants in both commands")
        source.write_text(json.dumps(dict(type="FeatureCollection",features=tail,links=[dict(rel="about",href="about")])))
        unknown = rows(call("diff", FALL,str(source)))
        assert len(unknown)==20 and {r["changes"] for r in unknown} == {"before_only_unverified"}
        print("unbounded local input:",len(unknown),"unverified memberships")
        for report,phase,start,end in [
            ("gaps",0,RANGE[1],RANGE[3]),("gaps",5,"2024-11-03T05:00:00Z","2024-11-03T06:00:00Z")]:
            receipt = Path(tmp)/"receipt.json"
            result = call("coverage",FALL,"--minutes","15","--phase-minutes",str(phase),
                          "--start",start,"--end",end,"--report",report,"--receipt",str(receipt))
            r = json.loads(receipt.read_text())
            assert (r["phase_minutes"],r["data_rows"]) == (phase, 0 if phase==0 else 1)
            repeat = subprocess.run([sys.executable,"tools/replay_receipt.py",str(receipt),FALL],
                                    cwd=ROOT,capture_output=True)
            assert repeat.returncode==0 and repeat.stdout==result.stdout.encode(), repeat.stderr
            print("receipt",r["start"],r["phase_minutes"],r["data_rows"],r["csv_sha256"])


if __name__ == "__main__":
    main()
