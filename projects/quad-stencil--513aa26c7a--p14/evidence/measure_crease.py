"""Measure a ring crease and its response to a local edit via the public CLI."""
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]

def run(*args, expected=0):
    result = subprocess.run([sys.executable, "-B", str(root/"quad_stencil.py"), *map(str,args)],
                            text=True, capture_output=True)
    if result.returncode != expected:
        raise RuntimeError(result.stderr or result.stdout)
    return result

def positions(path):
    return [tuple(map(float,row.split()[1:])) for row in path.read_text().splitlines() if row.startswith("v ")]

source = root / "fixtures/cube.obj"
with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp)
    height = {}
    for mode, sharp in (("smooth", 0), ("one_sharp_level", 1), ("two_sharp_levels", 2)):
        tags = ["--crease", "5,6,7,8,5", "--sharp-levels", str(sharp)] if sharp else []
        bundle = folder / mode
        run("build", source, "--out", bundle, "--levels", "2", *tags)
        height[mode] = positions(bundle/"mesh.obj")[4][2]
    assert height["smooth"] < height["one_sharp_level"] < height["two_sharp_levels"] == 1
    table = bundle/"stencils.json"
    coords = positions(bundle/"mesh.obj")
    weights = json.loads(table.read_text())["weights"]
    edited = folder/"edit.obj"
    edited.write_text(source.read_text().replace("v -1 -1  1", "v -1 -1  3", 1))
    run("replay", table, edited, "--out", folder/"replay.obj")
    run("build", edited, "--out",folder/"rebuilt", "--levels", "2", *tags)
    played = positions(folder/"replay.obj")
    fresh = positions(folder/"rebuilt"/"mesh.obj")
    err = max(math.dist(p,q) for p,q in zip(played,fresh,strict=True))
    drift = max(abs(q[2]-p[2]-2*dict(w).get(5,0)) for p,q,w in zip(coords,played,weights,strict=True))
    assert max(err,drift) < 1e-12
    bad = run("build", source, "--crease", "1,7", "--out", folder/"invalid", expected=2)
    assert not (folder/"invalid").exists()
    print(json.dumps({"input":"fixtures/cube.obj","levels":2,"loop":[5,6,7,8,5],
                      "heights_of_vertex_5":height,"edited_control_5_dz":2,
                      "replayed_vertices":len(played),"maximum_replay_rebuild_distance":err,
                      "largest_predicted_z_shift_error":drift,
                      "vertex_5_stencil":json.loads(run("query",table,5).stdout),
                      "rejected_body_diagonal":bad.stderr.strip()}, indent=2))
