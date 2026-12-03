"""Recompute the common period as an intersection of independent CLI runs."""
import csv
import json
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parents[2]
def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))

with tempfile.TemporaryDirectory() as temp:
    tmp = Path(temp)
    def call(src, tag, *args):
        out = tmp/tag
        subprocess.run([sys.executable, str(root/"baseflow.py"),str(src),str(out),*args],
                       check=True,stdout=subprocess.DEVNULL)
        return out
    def fixture(tag, values):
        f = tmp/(tag+".csv")
        with f.open("w",newline="") as stream:
            w = csv.writer(stream)
            w.writerow("monitoring_location_id,time,parameter_code,statistic_id,unit_of_measure,value".split(","))
            for day,value in enumerate(values):
                w.writerow(["CHECK",date(2024,2,1)+timedelta(days=day),"00060","00003","ft^3/s",value])
        return f
    def compare(src,tag,k):
        multiple=call(src,tag+"-comp","--compare-phases","--block-days",str(k),"--phase",str(k-1))
        phases = [rows(call(src,f"{tag}-{i}","--block-days",str(k),"--phase",str(i))/"daily.csv") for i in range(k)]
        common = set.intersection(*[{r["time"] for r in phase if r["base"]!=""} for phase in phases])
        table = rows(multiple/"phase-daily.csv")
        assert {r["time"] for r in table if r["common"]=="True"}==common
        assert all(not r["common_spread"] for r in table if r["time"] not in common)
        denominator = sum(D(r["total"]) for r in phases[0] if r["time"] in common)
        for i,row in enumerate(rows(multiple/"phase-summary.csv")):
            assert int(row["common_days"])==len(common)
            assert D(row["common_total_ft3"])==denominator*86400
            numerator=sum(D(r["base"]) for r in phases[i] if r["time"] in common)
            assert D(row["common_base_ft3"])==numerator*86400
            assert row["common_bfi"]==(str(numerator/denominator) if denominator else "")
            assert [r["base"] for r in phases[i]]==[r[f"base_{i}"] for r in table]
        print(tag,len(common),"common days, measured ft3:",denominator*86400)
        return common
    real=compare(root/"examples"/"difficult-run.csv","Difficult Run",5)
    assert len(real)==344
    common=compare(fixture("gap",[5,6,2,6,4,8,3,6]*3+[""]+[6,7,2,8,4,9,2,5]*3),"two periods",2)
    assert any(d<"2024-02-25" for d in common) and any(d>"2024-02-25" for d in common) and "2024-02-25" not in common
    assert not compare(fixture("short",[3,1,4,0]),"unsupported",2)
    lone=call(fixture("original",[8,2,6,4,10,"",9,3,11]),"original-check","--block-days","1")
    day=rows(lone/"daily.csv")[7]
    assert day["status"]=="turn" and day["base"]==day["quick"]==""
    stats=json.loads((lone/"summary.json").read_text())
    assert (stats["isolated_turns"],stats["linked_turns"])==(1,2)
    circles=ET.parse(lone/"hydrograph.svg").getroot().findall(".//{*}circle")
    print("Isolated turn:",day["time"],[c.find('{*}title').text for c in circles if c.find('{*}title') is not None])
    assert any(c.get("fill")=="#ffffff" and "2024-02-08" in c.findtext("{*}title","") for c in circles)
