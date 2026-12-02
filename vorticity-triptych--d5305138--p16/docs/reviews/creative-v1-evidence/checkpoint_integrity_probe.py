"""Fresh post-recovery test: does the checkpoint checksum bind the aperture mask?"""
from pathlib import Path
import argparse,re
import hashlib,json,os,platform,subprocess,sys,time
import numpy as np
ROOT=Path(__file__).resolve().parents[3];E=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from tidal.core import Fluid
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--run-name',default='recovery-checkpoint-probe-01',help='Fresh child directory name; existing evidence is never overwritten.')
args=parser.parse_args()
if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',args.run_name):raise ValueError('run-name must be a simple safe directory name')
OUT=E/args.run_name;OUT.mkdir(exist_ok=False)
source=ROOT/'outputs/master/checkpoints/frame-0864.npz'
with np.load(source,allow_pickle=False) as z:data={k:z[k].copy() for k in z.files}
metadata=json.loads(str(data['metadata']));original_gap=metadata['gap'];assert original_gap==.52
metadata['gap']=0.0;data['metadata']=np.array(json.dumps(metadata,ensure_ascii=False))
changed=OUT/'changed-aperture-checkpoint.npz';np.savez_compressed(changed,**data)
original=Fluid.load(source);loaded=Fluid.load(changed)
flux=max(float(np.max(np.abs(loaded.u[~loaded.open_u]))),float(np.max(np.abs(loaded.v[~loaded.open_v]))))
closed_dye=int(np.count_nonzero(loaded.dye[:,~loaded.dye_fluid]))
cmd=[sys.executable,'-m','tidal','resume','--checkpoint',str(changed),'--frames','0','--output',str(OUT/'resaved-changed-aperture.npz')]
t=time.monotonic();p=subprocess.run(cmd,cwd=ROOT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},text=True,capture_output=True)
(OUT/'stdout.txt').write_text(p.stdout);(OUT/'stderr.txt').write_text(p.stderr)
result={'reviewer':'/root/review_creative','reviewed_commit':'a5fb2bfd4ba7f92733f80edd2d6a9c3dd68c746c','fresh_execution_after_recovery':True,'source_path':str(source.relative_to(ROOT)),'source_file_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source_frame':864,'original_gap':original_gap,'modified_metadata_gap':0.0,'array_bytes_untouched':all(np.array_equal(getattr(original,k),getattr(loaded,k)) for k in ('u','v','p','dye')),'stored_state_hash_untouched':True,'original_state_hash':original.state_hash(),'modified_state_hash':loaded.state_hash(),'equal_hash':original.state_hash()==loaded.state_hash(),'different_fluid_cells':int(np.count_nonzero(original.fluid!=loaded.fluid)),'original_fluid_components':original.components,'modified_fluid_components':loaded.components,'modified_closed_face_max':flux,'modified_dye_samples_inside_solid':closed_dye,'mutated_file_sha256':hashlib.sha256(changed.read_bytes()).hexdigest(),'cli':{'argv':cmd,'cwd':str(ROOT),'exit_code':p.returncode,'seconds':time.monotonic()-t,'stdout':p.stdout,'stderr':p.stderr},'expected':'Reject a checkpoint whose aperture differs from the hashed or reconstructable state before returning a verified Fluid or saving a resumed checkpoint.','scope':'Does not assert original committed checkpoints are damaged; tests corrupted metadata handling.'}
(OUT/'result.json').write_text(json.dumps(result,indent=2)+'\n')
(OUT/'environment.json').write_text(json.dumps({'python':sys.version,'numpy':np.__version__,'platform':platform.platform()},indent=2)+'\n')
assert result['equal_hash'] and result['array_bytes_untouched'] and result['different_fluid_cells']>0 and flux>1e-3 and p.returncode==0
print(json.dumps(result,indent=2),flush=True)
