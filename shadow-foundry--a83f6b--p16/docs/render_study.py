"""Run from project root with Blender 4.3: blender -b -t 4 -P docs/render_study.py"""
import json
from math import isclose
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.wm.obj_import(filepath=str(root / "examples/tide-gate/hull.obj"), forward_axis="Y", up_axis="Z")
sculpture = bpy.context.selected_objects[0]
mesh = bmesh.new()
mesh.from_mesh(sculpture.data)
facts = dict(vertices=len(mesh.verts), faces=len(mesh.faces), volume=mesh.calc_volume(signed=True),
             two_face_edges=all(edge.is_manifold for edge in mesh.edges))
assert (facts["vertices"], facts["faces"], facts["two_face_edges"]) == (140, 138, True), facts
assert isclose(facts["volume"], 60, rel_tol=0, abs_tol=1e-10), facts
mesh.free()
drawing = json.loads((root / "examples/tide-gate.json").read_text())
for view in ("front", "right", "top"):
    actual = []
    for row, line in enumerate(drawing[view]):
        marks = []
        for col in range(len(line)):
            if view == "front":
                origin, direction = (col+.5, -2, 4.5-row), (0, 1, 0)
            elif view == "right":
                origin, direction = (9, col+.5, 4.5-row), (-1, 0, 0)
            else:
                origin, direction = (col+.5, 3.5-row, 7), (0, 0, -1)
            hit = sculpture.ray_cast(Vector(origin), Vector(direction))[0]
            marks.append("#" if hit else ".")
        actual.append("".join(marks))
    assert actual == drawing[view], (view, actual)
    print("BLENDER RAYS", view, actual)
print("BLENDER GEOMETRY", json.dumps(facts, sort_keys=True))

def material(obj, name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    obj.data.materials.append(mat)

material(sculpture, "Fired ochre", (.47, .16, .075))
bpy.ops.mesh.primitive_plane_add(size=200, location=(3, 2, -.012))
material(bpy.context.object, "Studio paper", (.72, .64, .52))
world = bpy.data.worlds.new("Ambient studio")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (.79,.85,1,1)
world.node_tree.nodes["Background"].inputs[1].default_value = .33
scene.world = world
aim = Vector((3.5, 1.8, 2.4))
for position, energy, size in [((-3, -4, 13), 1800, 7), ((8, 6, 10), 1000, 6)]:
    bpy.ops.object.light_add(type="AREA", location=position)
    lamp = bpy.context.object
    lamp.data.energy, lamp.data.size = energy, size
    lamp.rotation_euler = (aim - lamp.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.object.camera_add(location=(12, -12, 9.8))
camera = bpy.context.object
camera.rotation_euler = (aim - camera.location).to_track_quat("-Z", "Y").to_euler()
camera.data.type, camera.data.ortho_scale = "ORTHO", 13.2
scene.camera = camera
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
scene.cycles.use_denoising = False
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 820, 540, 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(root / "docs/tide-gate.png")
bpy.ops.render.render(write_still=True)
