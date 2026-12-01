"""Run from the P03 directory. Check the rotated geometry and its raw view summaries."""
import csv
import zipfile
from collections import defaultdict
from statistics import mean

with open("transfer-evidence/meshes.csv") as f:
    meshes = list(csv.DictReader(f))
with open("transfer-evidence/views.csv") as f:
    views = list(csv.DictReader(f))
locks = {r["mesh"]: set(r["locks"].split()) for r in meshes if r["frame"] == "canonical"}
data = defaultdict(list)
with zipfile.ZipFile("transfer-evidence/rotated-models.zip") as archive:
    assert len(archive.namelist()) == 36
    for row in meshes:
        name, frame = row["mesh"], row["frame"]
        lines = archive.read(f"{name}/{frame}.obj").splitlines()
        assert sum(line.startswith(b"f ") for line in lines) == int(row["actual_faces"])
        new = set(row["locks"].split())
        j = len(locks[name]&new) / len(locks[name]|new)
        assert j == float(row["lock_jaccard"]) and row["reverse_order_same"] == "1"
        vs = [r for r in views if r["mesh"] == name and r["frame"] == frame]
        assert len(vs) == 24
        p, free = (mean(float(r[col]) for r in vs) for col in ("p95_px","free_p95_px"))
        assert abs(p - float(row["held_px"])) < 1e-12
        data[frame].append((p,free,j,p>free))
        if name == "braid-1":
            print(name,frame,p,free,sorted(new))
for frame, values in data.items():
    p,free,j,losses = zip(*values)
    print(frame,1-mean(p)/mean(free),mean(j),sum(losses))
