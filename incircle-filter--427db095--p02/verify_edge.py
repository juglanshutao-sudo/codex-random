"""Check V3 through the CLI against exact radius-five geometry, see PROTOCOL."""
import itertools
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def call(file, axis, steps):
    cmd = [sys.executable,"-B",str(ROOT/"incircle.py"),"edge-walk",str(file),
           "--steps",str(steps),"--axis",axis]
    return json.loads(subprocess.check_output(cmd))


def runs(rows):
    groups = itertools.groupby(rows, key=lambda r:not r["exact_stages"])
    out = []
    for certified, group in groups:
        block = list(group)
        out.append(dict(first=block[0]["step"],last=block[-1]["step"],
                        mode="certified" if certified else "exact"))
    return out


def main():
    base = ROOT/"samples/ring-edge.json"
    report = {}
    for axis, steps in (("x",32),("x",256),("y",4)):
        data = call(base,axis,steps)
        for r in data["rows"]:
            x,y = [Fraction(float.fromhex(v)) for v in r["query_hex"]]
            radius_error = x*x + y*y - 25
            want = "keep" if radius_error > 0 else "flip" if radius_error < 0 else "tie"
            assert r["eligible"] and r["oracle"] == r["filtered"] == want
        report[f"{axis}_{steps}"] = dict(**data["summary"], certificate_runs=runs(data["rows"]),
                                          baseline_error_steps=[r["step"] for r in data["rows"]
                                                                if r["baseline"]!=r["oracle"]])
    assert report["x_32"]["baseline_action_errors"] > 0
    for r in call(base,"x",0)["rows"]:
        assert r["exact_stages"] == ["incircle"] and r["oracle"] == "tie"
    invalid = {"concave":[[0,0],[4,0],[1,1],[0,4]],
               "collinear":[[0,0],[1,1],[2,2],[0,3]],
               "duplicate":[[0,0],[1,0],[1,1],[1,1]],
               "crossed_order":[[0,0],[2,2],[0,2],[2,0]]}
    report["nonconvex"] = {}
    with TemporaryDirectory(prefix="p02-") as tmp:
        path = Path(tmp)/"quad.json"
        for name,pts in invalid.items():
            path.write_text(json.dumps(dict(points=pts)))
            r = call(path,"x",0)["rows"][0]
            assert not r["eligible"] and r["filtered"] == "ineligible"
            report["nonconvex"][name] = dict(eligible=r["eligible"],label=r["filtered_label"],
                                             action=r["filtered"])
        pts = json.loads(base.read_text())["points"]
        path.write_text(json.dumps(dict(points=[pts[2],pts[1],pts[0],pts[3]])))
        backward = call(path,"x",32)
        assert backward["summary"]["oracle_actions"] == report["x_32"]["oracle_actions"]
        assert backward["summary"]["filtered_label_errors"] == 0
        report["reversed_boundary"] = backward["summary"]
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    main()
