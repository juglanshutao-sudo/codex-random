"""Run with blender -b -t 1 -P examples/export_collar.py to export the sample."""
from math import cos, pi, sin
from pathlib import Path

import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
# A reducer for a round duct: two open rims and a flared middle section.
segments = 12
profile = [(0.0, 1.0), (0.15, 1.0), (0.48, 0.70), (0.68, 0.70)]
xyz = [(radius * cos(2*pi*i/segments), radius * sin(2*pi*i/segments), z)
       for z, radius in profile for i in range(segments)]
faces = []
for row in range(len(profile) - 1):
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((row*segments+i, row*segments+j,
                      (row+1)*segments+j, (row+1)*segments+i))
mesh = bpy.data.meshes.new('Duct reducer')
mesh.from_pydata(xyz, [], faces)
mesh.update()
obj = bpy.data.objects.new('Duct_reducer', mesh)
bpy.context.collection.objects.link(obj)
bpy.ops.wm.obj_export(filepath=str(Path(__file__).with_name('collar.obj')),
                      export_materials=False, export_uv=False)
