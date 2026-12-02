"""Independently scan the saved baseline and repaired OBJ using Blender's BVH."""
import json
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
direction = Vector((.137, .193, 1)).normalized()


def import_cells(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=str(root/"examples"/folder/"hull.obj"), forward_axis="Y", up_axis="Z")
    obj = bpy.context.selected_objects[0]
    cells = set()
    for x in range(7):
        for y in range(4):
            for z in range(5):
                # Repeated intersections along a skew ray avoid coplanar grid edges.
                origin = Vector((x+.5, y+.5, z+.5))
                crossings = 0
                while True:
                    hit, location, normal, face = obj.ray_cast(origin, direction)
                    if not hit:
                        break
                    crossings += 1
                    origin = location + direction*.0001
                if crossings % 2:
                    cells.add((x, y, z))
    return cells, obj


before, _ = import_cells("marked-plan")
after, obj = import_cells("supported-plan")
assert len(before) == 60 and len(after) == 62
assert after-before == {(3,0,0), (3,3,0)} and not (before-after)
source = json.loads((root/"examples/supported-plan/input.json").read_text())
total = 0
for view in ("front", "right", "top"):
    for row, line in enumerate(source[view]):
        for col, ink in enumerate(line):
            rays = {"front": ((col+.5,-2,4.5-row),(0,1,0)),
                    "right": ((9,col+.5,4.5-row),(-1,0,0)),
                    "top": ((col+.5,3.5-row,7),(0,0,-1))}
            origin, cast = rays[view]
            assert obj.ray_cast(Vector(origin), Vector(cast))[0] == (ink=="#"), (view,row,col)
            total += 1
print("BLENDER REPAIR", "baseline",len(before),"repaired",len(after),"added",sorted(after-before),"matching rays",total)
