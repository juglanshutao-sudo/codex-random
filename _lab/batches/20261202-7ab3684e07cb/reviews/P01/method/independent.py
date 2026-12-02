"""Run where the frozen loom.py is present. This deliberately enumerates bit completions."""
import itertools
import json
import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0, str(Path.cwd()))
from loom import replay

depth, groups = 3, 2
source = bytes([0, 93, 26, 192, 234, 119])
configs = {"contiguous":[0,1,2,3,4,5], "round_robin":[0,3,1,4,2,5],
           "shifted":[0,3,4,1,2,5]}
possible = {}
for name, order in configs.items():
    pairs=[]
    for ds in itertools.product((0, 1), repeat=6):
        wire=[ds[i] for i in order]+[sum(ds[:3])%2,sum(ds[3:])%2]
        pairs.append((ds,wire))
    possible[name]=pairs
hist={k:Counter() for k in configs}
for pattern in range(256):
    erased=[k for k in range(8) if pattern >> k & 1]
    result=replay(dict(groups=groups,depth=depth,source_hex=source.hex(),erased_slots=erased))
    for name, order in configs.items():
        found=result['layouts'][name]
        full=[source[i] for i in order] + [source[0]^source[1]^source[2],source[3]^source[4]^source[5]]
        assert list(found['wire_data_source_ids']) == order
        assert found['observed_wire_bytes'] == [v if i not in erased else None for i,v in enumerate(full)]
        decoded=[0]*6
        for bit in range(8):
            feasible=[ds for ds,wire in possible[name] if all(wire[i]==(b>>bit&1) for i,b in enumerate(full) if i not in erased)]
            for i in range(6):
                vals={ds[i] for ds in feasible}
                if len(vals)>1:
                    decoded[i]=None
                elif decoded[i] is not None:
                    decoded[i] |= next(iter(vals))<<bit
        assert found['decoded_source_bytes']==decoded
        hist[name][decoded.count(None)]+=1
print("768 layout/mask pairs, 6144 individual bit problems, 64 independent legal codewords each")
print("Unidentified slots conditional on all frame masks:",json.dumps(hist,sort_keys=True))
from subprocess import run
cfg=Path("review-bad.json")
cfg.write_text(json.dumps(dict(groups=2,depth=3,source_hex=source.hex(),erased_slots=[2,2])))
res=run([sys.executable,'-B','loom.py','replay',str(cfg)],capture_output=True,text=True)
print("duplicate slot CLI",res.returncode,res.stderr.strip())
assert res.returncode==2
