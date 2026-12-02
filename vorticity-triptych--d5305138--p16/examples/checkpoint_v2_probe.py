"""Owner V2 evidence: reviewer trigger, zero-step CLI, immutable V1 and real replay."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys,time
import numpy as np
from tidal.core import Fluid
from tidal.checkpoint import legacy_hash

def sha(path):return hashlib.file_digest(Path(path).open('rb'),'sha256').hexdigest()

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=Path('evidence/v2/probe-01'));a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    source=Path('outputs/master/checkpoints/frame-0864.npz')
    with np.load(source,allow_pickle=False) as z:data={k:z[k].copy() for k in z.files}
    m=json.loads(str(data['metadata']));m['gap']=0.;data['metadata']=np.array(json.dumps(m,ensure_ascii=False))
    changed=a.output/'changed-gap.npz';np.savez_compressed(changed,**data)
    target=a.output/'existing-output.npz';target.write_bytes(b'preserve this existing destination on invalid input')
    sentinel=sha(target)
    cmd=[sys.executable,'-m','tidal','resume','--checkpoint',str(changed),'--frames','0','--output',str(target)]
    result=subprocess.run(cmd,text=True,capture_output=True)
    (a.output/'rejected-cli-stdout.txt').write_text(result.stdout)
    (a.output/'rejected-cli-stderr.txt').write_text(result.stderr)
    rejection={'argv':cmd,'returncode':result.returncode,'output_unchanged':sentinel==sha(target),'error':result.stderr,'input_sha256':sha(changed)}
    assert result.returncode==2 and rejection['output_unchanged']
    assert 'aperture' in result.stderr
    changed.unlink();target.unlink()
    timer=time.monotonic();sim=Fluid.load('outputs/master/checkpoints/frame-0576.npz')
    migration=sim.checkpoint_origin.copy()
    for _ in range(288):
        sim.step()
        if sim.frame%48==0:print(f'actual V2 replay: {sim.frame}/864',flush=True)
    expected=Fluid.load(source)
    equality={k:bool(np.array_equal(getattr(sim,k),getattr(expected,k))) for k in ('u','v','p','dye')}
    assert all(equality.values()) and sim.gap==expected.gap
    saved=a.output/'migrated-frame-0864.npz';sim.save(saved);restored=Fluid.load(saved)
    assert restored.state_hash()==sim.state_hash()
    with np.load(source,allow_pickle=False) as z:old=json.loads(str(z['metadata']))
    assert legacy_hash(sim,old['config'])==old['state_hash']
    history=json.loads(Path('evidence/v2/historical-bytes.json').read_text())
    assert all(sha(r['path'])==r['sha256'] for r in history['files'])
    report={'finding':'P16-CR-001','owner_status':'corrected_pending_independent_recheck','rejected_original_trigger':rejection,'legacy_migration':migration,'continued_frames':288,'start_frame':576,'end_frame':864,'array_bytes_equal_original_v1':equality,'legacy_state_hash':old['state_hash'],'current_state_hash':sim.state_hash(),'new_format_roundtrip_exact':True,'historical_files_unchanged':len(history['files']),'replay_wall_seconds':time.monotonic()-timer,'migrated_checkpoint':str(saved)}
    (a.output/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':main()
