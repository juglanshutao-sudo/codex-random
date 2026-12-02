"""Actual public-CLI continuation from a completed primary-run pair checkpoint."""
from pathlib import Path
import hashlib,json,subprocess,sys,time
import numpy as np
from tidal.comparison import Pair

source=Path('outputs/v3/checkpoints/pair-0288.npz')
output=Path('outputs/scratch/v3-public-pair-0312.npz')
cmd=[sys.executable,'-m','tidal','resume-pair','--checkpoint',str(source),'--frames','24','--output',str(output)]
start=time.perf_counter();process=subprocess.run(cmd,text=True,capture_output=True)
Path('evidence/v3/public-pair-stdout.txt').write_text(process.stdout)
Path('evidence/v3/public-pair-stderr.txt').write_text(process.stderr)
assert process.returncode==0
cli=Pair.load(output);direct=Pair.load(source)
source_identity=direct.physical_hash()
for _ in range(24):direct.step()
assert cli.physical_hash()==direct.physical_hash()
assert cli.flow_chain==direct.flow_chain
fields={f'{i}/{k}':bool(np.array_equal(getattr(a,k),getattr(b,k))) for i,(a,b) in enumerate(zip(cli.fields,direct.fields)) for k in ('u','v','p','dye')}
assert all(fields.values())
ledger_equal={m:{k:cli.ledger[m][k]==direct.ledger[m][k] for k in cli.ledger[m] if k!='transport_seconds'} for m in cli.ledger}
assert all(all(v.values()) for v in ledger_equal.values())
# Corrupt a bound aperture without touching arrays/checksum; actual public CLI must reject it.
with np.load(source,allow_pickle=False) as z:data={k:z[k].copy() for k in z.files}
meta=json.loads(str(data['metadata']));meta['gap']=.52;data['metadata']=np.array(json.dumps(meta,ensure_ascii=False))
bad=Path('outputs/scratch/v3-corrupt-pair.npz');bad.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(bad,**data)
sentinel=Path('outputs/scratch/v3-reject-target.npz');sentinel.write_bytes(b'original target unchanged')
before=hashlib.sha256(sentinel.read_bytes()).hexdigest()
reject_cmd=[sys.executable,'-m','tidal','resume-pair','--checkpoint',str(bad),'--frames','0','--output',str(sentinel)]
rejected=subprocess.run(reject_cmd,text=True,capture_output=True)
assert rejected.returncode==2 and hashlib.sha256(sentinel.read_bytes()).hexdigest()==before
result={'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'start_frame':288,'end_frame':312,'argv':cmd,'returncode':process.returncode,'physical_identity_before':source_identity,'physical_identity_after':cli.physical_hash(),'array_bytes_equal':fields,'deterministic_ledger_equal':ledger_equal,'flow_chain_equal':True,'complete_envelopes_can_differ_only_in_measured_transport_time':cli.state_hash()!=direct.state_hash(),'output_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'output_path_policy':'Generated CLI outputs are in ignored scratch; original full primary checkpoints remain deliverables.','corrupt_pair':{'argv':reject_cmd,'returncode':rejected.returncode,'stderr':rejected.stderr,'target_bytes_unchanged':True,'input_sha256':hashlib.sha256(bad.read_bytes()).hexdigest()},'wall_seconds':time.perf_counter()-start}
Path('evidence/v3/public-pair-replay.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
