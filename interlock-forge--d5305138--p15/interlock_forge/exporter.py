"""Audited manufacturing bundles, with motion certificates bound to recipes."""
import hashlib
from pathlib import Path
from . import __version__
from .model import validate_recipe,write_json
from .mesh import piece_mesh,audit_mesh,read_stl,write_stl,write_scad
from .validator import validate_trace

def export_bundle(recipe,solution,out_dir,geometry_only=False):
    r=validate_recipe(recipe);out=Path(out_dir)
    if out.exists() and any(out.iterdir()):raise ValueError(f'export destination is not empty: {out}')
    validation=None
    if not geometry_only:
        if not isinstance(solution,dict) or solution.get('status')!='solved' or solution.get('partial'):raise ValueError('export requires a complete solved trace, or explicitly --geometry-only')
        validation=validate_trace(r,solution)
        if not validation['valid']:raise ValueError('motion certificate rejected: '+'; '.join(validation['errors']))
    m=r['manufacturing'];pitch=m['pitch_mm'];inset=m['inset_mm'];prepared=[]
    for p in r['pieces']:
        vs,fs=piece_mesh(p['cells'],pitch,inset);audit=audit_mesh(vs,fs)
        if not audit['watertight'] or audit['surface_components']!=1 or audit['volume_mm3']<=0:raise ValueError(f"piece {p['id']}: manufacturing mesh is not one positive-volume closed manifold")
        prepared.append((p,vs,fs,audit))
    out.mkdir(parents=True,exist_ok=True);parts=[];assembly=['// Units: mm. Original assembly coordinates. Digital verification only.'];plate=['// Units: mm. Each part is seated on Z=0, spaced along X; no geometry changed.'];x=0.
    for p,vs,fs,audit in prepared:
        pid=p['id'];stl=out/f'{pid}.stl';scad=out/f'{pid}.scad'
        write_stl(stl,vs,fs,f'Interlock Forge {__version__} / {pid} / mm');write_scad(scad,vs,fs,pid,pitch,inset)
        roundtrip=audit_mesh(*read_stl(stl));bounds=audit['bounds_mm'];tol=max(1e-4,max(abs(c) for row in bounds for c in row)*2e-7)
        if not roundtrip['watertight'] or roundtrip['surface_components']!=1 or roundtrip['volume_mm3']<=0:raise ValueError(f'{pid}: serialized STL failed topology audit')
        if any(abs(bounds[i][k]-roundtrip['bounds_mm'][i][k])>tol for i in range(2) for k in range(3)) or abs(audit['volume_mm3']-roundtrip['volume_mm3'])>max(1e-4,audit['volume_mm3']*1e-5):raise ValueError(f'{pid}: binary STL dimensions or volume changed beyond float32 tolerance')
        size=[round(bounds[1][k]-bounds[0][k],6) for k in range(3)];colour=[int(p['colour'][i:i+2],16)/255 for i in (1,3,5)]
        assembly.append(f'color({colour}) import("{pid}.stl");')
        plate.append(f'translate({[round(x-bounds[0][0],6),-bounds[0][1],-bounds[0][2]]}) color({colour}) import("{pid}.stl");');x+=size[0]+pitch
        parts.append({'id':pid,'logical_voxels':len(p['cells']),'colour':p['colour'],'stl':stl.name,'scad':scad.name,'size_mm':size,'mesh':audit,'serialized_stl_audit':roundtrip,'stl_sha256':hashlib.sha256(stl.read_bytes()).hexdigest()})
    (out/'assembly.scad').write_text('\n'.join(assembly)+'\n');(out/'print-plate.scad').write_text('\n'.join(plate)+'\n')
    manifest={'schema':1,'software_version':__version__,'recipe_hash':r['fingerprint'],'title':r['title'],'units':'mm','nominal_pitch_mm':pitch,'per_surface_inset_mm':inset,'nominal_interface_gap_mm':2*inset,
              'manufacturing_method':'exact whole-piece L-infinity erosion; shared face bridges preserved','motion_certified':validation is not None,'targets_met':solution.get('targets_met') if isinstance(solution,dict) else None,
              'physical_status':'digitally verified only; no physical print or fit test','stl_precision':'binary float32; independent serialized topology, volume and bounds audit','coordinate_system':'STLs retain assembly coordinates; print-plate.scad translates each part to the bed','parts':parts}
    write_json(out/'recipe.json',r);write_json(out/'manifest.json',manifest)
    if validation is not None:write_json(out/'solution.json',solution);write_json(out/'trajectory-validation.json',validation)
    return manifest
