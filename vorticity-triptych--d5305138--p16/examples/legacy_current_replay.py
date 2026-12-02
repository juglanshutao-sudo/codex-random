"""Verify final transport-enabled core preserves the original default V1 trajectory."""
from pathlib import Path
import json,time,hashlib,tempfile
import numpy as np
from tidal.core import Fluid
from tidal.checkpoint import legacy_hash
source=Path('outputs/master/checkpoints/frame-0576.npz')
with np.load(source,allow_pickle=False) as z:meta=json.loads(str(z['metadata']))
sim=Fluid.load(source);started=time.perf_counter()
for _ in range(24):sim.step()
known='98d929625ee28c03a20fa3e6d0c8ed4e7f139d823f53140609732f1daea6df9a'
actual=legacy_hash(sim,meta['config']);assert actual==known
with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'migrated-0600.npz';sim.save(p);restored=Fluid.load(p)
    assert restored.state_hash()==sim.state_hash()
    file_hash=hashlib.sha256(p.read_bytes()).hexdigest()
result={'source':str(source),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'continued_frames':24,'frame':sim.frame,'current_config':sim.cfg.__dict__,'known_v1_600_state_hash':known,'actual_legacy_state_hash':actual,'current_state_hash':sim.state_hash(),'new_save_and_reload_exact':True,'temporary_saved_file_sha256':file_hash,'seconds':time.perf_counter()-started}
Path('evidence/v3/legacy-current-replay.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
