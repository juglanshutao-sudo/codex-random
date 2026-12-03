"""Independent CLI replay of the public examples and a short vector at 180°."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def run(*args):
    return subprocess.run([sys.executable, str(ROOT/"map_holdout.py"), *map(str,args)], capture_output=True, text=True)


def audit(source, folder, origin, *args):
    result = run(source,"--origin",*origin,"--out",folder,*args)
    assert result.returncode == 0, (result.returncode, result.stderr)
    summary = json.loads((folder/"summary.json").read_text())
    vectors = json.loads((folder/"vectors.geojson").read_text())
    with (folder/"points.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert summary["input_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    return summary, vectors["features"], rows


with tempfile.TemporaryDirectory() as parent:
    work = Path(parent)
    for name,origin,key,held,total in [
        ("saigon",(106.7,10.78),3,72.534,6),
        ("boston",(-71.06,42.36),7,20.835,8),
    ]:
        path = ROOT/f"examples/{name}/annotation.json"
        listing = run(path,"--list")
        ident = listing.stdout.strip()
        assert listing.returncode == 0
        s, v, rows = audit(path, work/name, origin, "--map",ident)
        assert int(rows[0]["point"]) == key and abs(float(rows[0]["held_m"])-held)<0.0006
        assert len(v) == s["valid_holdouts"] == total and s["annotation"] == ident
        print(name, ident, f"holdouts {len(rows)}/{total}", "top", key, rows[0]["hull"],
              round(float(rows[0]["fit_m"]),3), round(float(rows[0]["held_m"]),3), "m")

    # A small equatorial sheet straddling the antimeridian. The holdout for
    # the first mark is just on the opposite side, only about 223 m away.
    a = json.loads((ROOT/"examples/saigon/annotation.json").read_text())
    a["id"] = "synthetic-dateline"
    a["target"] = {"source": "urn:example:synthetic-sheet"}
    marks = [((1,1),(179.999,0.001)), ((0,0),(179.999,0)),
             ((2,0),(-179.997,0)), ((0,2),(179.999,0.002)), ((2,2),(-179.997,0.002))]
    a["body"]["features"] = [dict(type="Feature", properties=dict(resourceCoords=xy),
                                   geometry=dict(type="Point",coordinates=ll)) for xy,ll in marks]
    path = work/"dateline.json"
    path.write_text(json.dumps(a))
    s, features, rows = audit(path, work/"date", (180,0))
    first = next(x for x in features if x["properties"]["point"]==1)
    geom = first["geometry"]
    parts = [geom["coordinates"]] if geom["type"]=="LineString" else geom["coordinates"]
    biggest = max(abs(a[0]-b[0]) for part in parts for a,b in zip(part,part[1:]))
    assert abs(first["properties"]["held_m"]-222.639)<0.01
    print("dateline", geom["type"], "part(s)", len(parts), "metric length",round(first["properties"]["held_m"],3),
          "m; largest segment longitude change",round(biggest,6),"deg", parts)
    print("RFC 7946 antimeridian rendering:", "PASS" if biggest<=180 else "FAIL")
