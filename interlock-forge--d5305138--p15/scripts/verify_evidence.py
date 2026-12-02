"""Generate current verification evidence; never imports prior output as a result."""
import argparse
import json
from pathlib import Path
import platform
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from interlock_forge import __version__
from interlock_forge.model import load_recipe,revised,write_json
from interlock_forge.solver import analyse,solve
from interlock_forge.validator import validate_trace
from interlock_forge.exporter import export_bundle
from interlock_forge.mesh import audit_mesh,read_stl
from tests.occupancy_oracle import first_release

def main():
    p=argparse.ArgumentParser();p.add_argument('--export-dir',default='examples/exports');p.add_argument('--evidence-dir',default='evidence');a=p.parse_args();out=Path(a.export_dir);ev=Path(a.evidence_dir);ev.mkdir(parents=True,exist_ok=True)
    reports=[];oracles=[]
    for slug in ('apprentice','paired-slide','changed-key'):
        r=load_recipe(ROOT/'examples'/f'{slug}.json');s=analyse(r);v=validate_trace(r,s)
        if s['status']!='solved' or not s['targets_met'] or not v['valid']:raise ValueError(slug+' verification failed')
        bundle=export_bundle(r,s,out/slug);reports.append({'study':slug,'recipe_hash':r['fingerprint'],'expanded':s['expanded'],'discovered':s['discovered'],'metrics':s['metrics'],'first_release':s['first_release'],'validation':v,'manufactured_parts':len(bundle['parts'])});print(slug,'verified',len(bundle['parts']),'parts')
    for slug,key in (('apprentice','A'),('paired-slide','A'),('paired-slide','B'),('changed-key','B')):
        r=load_recipe(ROOT/'examples'/f'{slug}.json');oracles.append({'study':slug,'key':key,'recipe_hash':r['fingerprint'],'oracle':first_release(r,key)})
    r=load_recipe(ROOT/'examples'/'paired-slide.json');oracles.append({'study':'paired-slide','key':'A','max_group':1,'recipe_hash':r['fingerprint'],'oracle':first_release(r,'A',max_group=1)})
    boundaries=[]
    for limits in ({'max_nodes':0},{'max_nodes':1},{'max_states':1},{'max_depth':1},{'radius':0},{'max_group':1}):
        s=solve(r,**limits);boundaries.append({'limits':limits,**{k:s[k] for k in ('status','reason','expanded','discovered','clipped')}})
    strict=revised(r,lambda v:v['goals'].update(recursive_depth=1),'verification of incompatible strict target');s=solve(strict);boundaries.append({'case':'group puzzle does not satisfy strict direct-key prefix','recipe_hash':strict['fingerprint'],'status':s['status'],'reason':s['reason']})
    write_json(ev/'recovery-verification.json',{'version':__version__,'studies':reports});write_json(ev/'independent-oracle.json',oracles);write_json(ev/'search-boundaries.json',boundaries)
    destination=ev/'scad-roundtrip-A.stl';command=['openscad','--export-format','binstl','-o',str(destination),str(out/'paired-slide'/'A.scad')];run=subprocess.run(command,text=True,capture_output=True);(ev/'openscad.log').write_text('COMMAND: '+' '.join(command)+'\n'+run.stdout+run.stderr)
    if run.returncode:raise ValueError('OpenSCAD failed; see openscad.log')
    audit=audit_mesh(*read_stl(destination));source=audit_mesh(*read_stl(out/'paired-slide'/'A.stl'))
    if not audit['watertight'] or audit['surface_components']!=1 or abs(audit['volume_mm3']-source['volume_mm3'])>1e-3 or audit['bounds_mm']!=source['bounds_mm']:raise ValueError('OpenSCAD roundtrip geometry mismatch')
    write_json(ev/'scad-roundtrip.json',{'command':command,'audit':audit,'source_audit':source,'same_bounds':audit['bounds_mm']==source['bounds_mm'],'volume_difference_mm3':audit['volume_mm3']-source['volume_mm3']})
    versions={'python':sys.version,'platform':platform.platform(),'package':__version__}
    for name,args in (('g++',['g++','--version']),('Blender',['blender','--version']),('OpenSCAD',['openscad','--version']),('FFmpeg',['ffmpeg','-version'])):
        v=subprocess.run(args,text=True,capture_output=True);versions[name]=(v.stdout+v.stderr).splitlines()[0]
    try:
        import numpy,PIL
        versions.update(numpy=numpy.__version__,Pillow=PIL.__version__)
    except ImportError:pass
    write_json(ev/'runtime.json',versions);print('Independent oracles, bounds, OpenSCAD roundtrip and runtime recorded.')

if __name__=='__main__':main()
