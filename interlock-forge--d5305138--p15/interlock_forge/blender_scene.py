"""Run using Blender's Python: blender --background --python ... -- input output."""
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector

def main():
    args=sys.argv[sys.argv.index('--')+1:];payload=json.loads(Path(args[0]).read_text());target=args[1]
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);points=[]
    for part in payload['parts']:
        mesh=bpy.data.meshes.new(part['id']);mesh.from_pydata(part['vertices'],[],part['faces']);mesh.update();obj=bpy.data.objects.new(part['id'],mesh);bpy.context.collection.objects.link(obj);points.extend(Vector(v) for v in part['vertices'])
        mat=bpy.data.materials.new('mat-'+part['id']);mat.use_nodes=True;bsdf=mat.node_tree.nodes.get('Principled BSDF');bsdf.inputs['Base Color'].default_value=(*part['colour'],1);bsdf.inputs['Roughness'].default_value=.62;obj.data.materials.append(mat)
    low=Vector([min(p[k] for p in points) for k in range(3)]);high=Vector([max(p[k] for p in points) for k in range(3)]);center=(low+high)/2;extent=max(high-low)
    bpy.ops.mesh.primitive_plane_add(size=extent*200,location=(center.x,center.y,low.z-.2));ground=bpy.context.object;mat=bpy.data.materials.new('warm-ground');mat.use_nodes=True;bsdf=mat.node_tree.nodes.get('Principled BSDF');bsdf.inputs['Base Color'].default_value=(.79,.76,.66,1);bsdf.inputs['Roughness'].default_value=.9;ground.data.materials.append(mat)
    bpy.ops.object.camera_add(location=center+Vector((1.8,-2.5,1.9))*extent);camera=bpy.context.object;camera.rotation_euler=(center-Vector((0,0,.03*extent))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=extent*1.95;bpy.context.scene.camera=camera
    for name,position,power,size in [('key',(-2,-3,5),750000,4),('fill',(3,-1,3),360000,3),('rim',(0,4,5),500000,3)]:
        data=bpy.data.lights.new(name,'AREA');data.energy=power*(extent/48)**2;data.shape='DISK';data.size=extent*size;obj=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(obj);obj.location=center+Vector(position)*extent;obj.rotation_euler=(center-obj.location).to_track_quat('-Z','Y').to_euler()
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=64;scene.cycles.use_denoising=False;scene.world.color=(.32,.32,.32);scene.render.resolution_x=1000;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=target;scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.render.film_transparent=False;bpy.ops.render.render(write_still=True);print('INTERLOCK_RENDER_COMPLETE',bpy.app.version_string,target)

if __name__=='__main__':main()
