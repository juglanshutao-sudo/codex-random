"""Blender 4.3 background script; render actual exported solids with raking light."""
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 36
scene.cycles.use_denoising = False
scene.render.resolution_x, scene.render.resolution_y = 850, 760
scene.render.resolution_percentage = 100
scene.world = bpy.data.worlds.new("Studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.29, .34, .39, 1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .30

def material(name, color, roughness):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color,1)
    shader.inputs["Roughness"].default_value = roughness
    return mat

def import_part(name, path, offset, mat):
    bpy.ops.wm.stl_import(filepath=str(path))
    obj = bpy.context.selected_objects[0]
    obj.name = name
    obj.location = offset
    obj.data.materials.append(mat)
    return obj

def aim(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def light(name, pos, energy, size, tint):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.shape, data.size, data.color = energy, "DISK", size, tint
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = pos
    aim(obj, (0,0,0))

resin = material("Ivory cast", (.89,.82,.65), .54)
panel = import_part("Night heron", ROOT/"demo/heron/panel.stl", (-39,-46,0), resin)
coupon = import_part("Calibration staircase", ROOT/"demo/staircase.stl", (-35,-67,0), resin)
bpy.ops.mesh.primitive_plane_add(size=2000, location=(0,0,-.12))
bpy.context.object.data.materials.append(material("Blue slate", (.032,.058,.069), .82))
light("Left window", (-110,-10,52), 300000, 52, (1,.90,.74))
light("Rear fill", (28,85,125), 110000, 98, (.74,.89,1))
bpy.ops.object.camera_add(location=(59,-132,167))
camera = bpy.context.object
aim(camera,(0,-4,0))
camera.data.type, camera.data.ortho_scale = "ORTHO", 151
camera.data.clip_end = 3000
scene.camera = camera
scene.render.filepath = str(ROOT/"evidence/studio.png")
bpy.ops.render.render(write_still=True)
