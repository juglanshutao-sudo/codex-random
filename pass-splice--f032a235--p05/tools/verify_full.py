"""Rebuild the full FORGE splice and check every output cell against original records."""
import argparse
from collections import Counter
import csv
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from project_forge import project

ROOT = Path(__file__).resolve().parents[1]


def read_original(archive):
    """Fixed upstream export uses 51 columns, DEPT/GR_STGC/CALI/PHIX at 1/28/19/41."""
    runs = {}
    with ZipFile(archive) as zipped:
        for label in ["main","repeat"]:
            member = next(m for m in zipped.namelist() if label.title()+" Pass" in m)
            data = zipped.read(member).decode("latin-1").splitlines()
            start = next(i for i,l in enumerate(data) if l.startswith("~A"))+1
            points = {}
            for line in data[start:]:
                fields = line.split()
                assert len(fields) == 51
                points[D(fields[0])] = [D(fields[i]) for i in (27,18,40)]
            runs[label] = points
    return runs


def check(report, runs):
    unit_factors = [D(1),D("25.4"),D(100)]
    priorities = [("main","repeat"),("repeat","main"),("main","repeat")]
    names = ["gamma","caliper","crossplot_porosity"]
    events, selected = Counter(), Counter()
    depths = sorted(runs["main"].keys() | runs["repeat"].keys())
    cells = 0
    with (report/"depth.csv").open() as stream, (report/"sources.csv").open() as trail:
        rows = csv.DictReader(stream)
        evidence = csv.DictReader(trail)
        for depth in depths:
            row = next(rows)
            target_depth = depth*D("0.3048")
            assert D(row["depth"]) == target_depth
            for i,(name,order) in enumerate(zip(names,priorities)):
                valid = []
                for rank,source in enumerate(order,1):
                    record = runs[source].get(depth)
                    raw = None if record is None else record[i]
                    trace = next(evidence)
                    assert (D(trace["depth"]),trace["target"],trace["source"],int(trace["rank"])) == (target_depth,name,source,rank)
                    if raw is None:
                        status = "absent"
                    elif raw == D("-999.25"):
                        status = "null"
                    else:
                        status = "alternate" if valid else "selected"
                        valid.append((rank,source,raw*unit_factors[i]))
                    assert trace["status"] == status
                    if raw is not None:
                        assert D(trace["raw_value"]) == raw
                if valid:
                    assert D(row[name]) == valid[0][2]
                    selected[name+"/"+valid[0][1]] += 1
                    if valid[0][0] > 1:
                        events["fallback"] += 1
                    if len(set(v for _,_,v in valid)) > 1:
                        events["conflict"] += 1
                else:
                    assert row[name] == ""
                    events["no_source"] += 1
                cells += 1
        assert next(rows,None) is None and next(evidence,None) is None
    saved = json.loads((report/"manifest.json").read_text())
    assert dict(events) == saved["events"]
    return {"original_rows":{s:len(run) for s,run in runs.items()}, "depth_range_ft":[str(depths[0]),str(depths[-1])],
            "overlap_depths":len(runs["main"].keys() & runs["repeat"].keys()),"union_depths":len(depths),
            "cells_checked":cells,"candidate_statuses_checked":2*cells,"events":dict(sorted(events.items())),
            "winner_counts":dict(sorted(selected.items()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        project(args.archive,path,full=True)
        config = json.loads((ROOT/"examples/forge/plan.json").read_text())
        config["grid"] = {"origin":"0","step":"0.1524","tolerance":"0.0001"}
        plan = path/"plan.json"
        plan.write_text(json.dumps(config))
        for command,folder in [("grid-check","diagnosis"),("merge","result")]:
            subprocess.run([sys.executable,"-B",str(ROOT/"splice.py"),command,str(plan),str(path/folder)],check=True,stdout=sys.stderr)
        output = check(path/"result",read_original(args.archive))
        diagnosis = json.loads((path/"diagnosis/summary.json").read_text())
        assert diagnosis["mergeable"]
        for s, quality in diagnosis["sources"].items():
            assert quality["states"] == {"exact":output["original_rows"][s]}
        output["grid"] = diagnosis
        artifacts = sorted((path/"result").iterdir())+sorted((path/"diagnosis").iterdir())
        output["report_sha256"] = {f"{f.parent.name}/{f.name}":hashlib.sha256(f.read_bytes()).hexdigest() for f in artifacts}
        print(json.dumps(output,indent=2))


if __name__ == "__main__":
    main()
