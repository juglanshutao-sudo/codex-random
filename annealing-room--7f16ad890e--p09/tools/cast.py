"""Recreate the three original glass studies with Blender 4.3 or newer."""
import bpy, math, os
from mathutils import Vector
from pathlib import Path
from math import sin, cos, pi
out = Path(__file__).resolve().parents[1]/'assets'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=56
scene.cycles.use_denoising=False
scene.cycles.max_bounces=14
scene.render.film_transparent=True
scene.render.resolution_x=460
scene.render.resolution_y=340
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Matte studio')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.19,.28,.33,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.8
def point_at(o, target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(3,-8,3.0))
cam=bpy.context.object
point_at(cam,(0,0,.98))
cam.data.type='ORTHO'
cam.data.ortho_scale=3.8
scene.camera=cam
for loc,power,size_y in [((-3,-4,5),700,4),((2.5,1.5,3),900,3),((-2,1,2),450,2),((1,-5,.5),180,2)]:
    bpy.ops.object.light_add(type='AREA',location=loc)
    lamp=bpy.context.object
    lamp.data.energy=power
    lamp.data.shape='RECTANGLE'
    lamp.data.size=.7
    lamp.data.size_y=size_y
    point_at(lamp,(0,0,1))
def surface(name, position, color, u=168, v=86):
    verts=[]; faces=[]
    for j in range(v):
        for i in range(u): verts.append(position(2*pi*i/u,2*pi*j/v))
    for j in range(v):
        for i in range(u):
            a=j*u+i;b=j*u+(i+1)%u;c=((j+1)%v)*u+(i+1)%u;d=((j+1)%v)*u+i
            faces.append((a,b,c,d))
    m=bpy.data.meshes.new(name)
    m.from_pydata(verts,[],faces)
    obj=bpy.data.objects.new(name,m)
    scene.collection.objects.link(obj)
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    p=mat.node_tree.nodes.get('Principled BSDF').inputs
    p['Base Color'].default_value=(*color,1)
    p['Metallic'].default_value=.23
    p['Roughness'].default_value=.13
    p['Transmission Weight'].default_value=.69
    p['Coat Weight'].default_value=.4
    p['IOR'].default_value=1.48
    obj.data.materials.append(mat)
    for poly in m.polygons: poly.use_smooth=True
    scene.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(obj,do_unlink=True)
def amber(u,v):
    r=.64+(.35+.030*cos(36*u+v))*cos(v)
    return (r*cos(u),-.45*sin(v)+.12*cos(u),.98+r*sin(u))
def flute(u,v):
    # Closed thick-walled ribbed vessel; the upper/lower turnarounds round its rims.
    z=sin(v); r=.69+.10*cos(v)+.12*z+.047*cos(24*u+.85*z)
    return (r*cos(u),r*sin(u),1.02+.90*z)
def shell(u,v):
    tube=.38+.043*cos(19*u+2*v)
    r=.64+tube*cos(v)
    return (r*cos(u),r*sin(u)*.82+.18*sin(v),.8+.55*sin(v)+.33*cos(u)+.10*cos(3*u))
surface('amber',amber,(1,.34,.043))
surface('flute',flute,(.12,.8,.76))
surface('shell',shell,(.50,.73,.16))
